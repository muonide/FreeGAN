#!/usr/bin/env python3
"""Read a sample of the curves a second time, to measure the reading error.

The first reading takes marker positions from the PDF. This one draws the page as an image, finds
the frame of the figure in it, and takes the middle of the colored pixels near each point. The
frame gives a new axis calibration. Give the directory with the PDFs. It writes readings.csv.
"""

import argparse
import csv
from pathlib import Path

import numpy as np
import pymupdf
import yaml

HERE = Path(__file__).resolve().parent
ZOOM = 6
# paper, curve, values at the left, right, bottom, and top line of the frame, color
SAMPLE = (
    ("chen2026cmoshemt", "vtc_6nm", (0, 5, 0, 5), (255, 0, 0)),
    ("chen2026cmoshemt", "vtc_7nm", (0, 5, 0, 5), (0, 0, 255)),
    ("chen2026cmoshemt", "vtc_8nm", (0, 5, 0, 5), (255, 0, 255)),
    ("chen2026cmoshemt", "e_gm", (1, 10, 0, None), (0, 0, 255)),
    ("nagy2017inverter", "vtc", (0, 4, None, 4), (0, 0, 255)),
    ("nagy2017inverter", "d_out", (0, 5, 0, 180), (0, 0, 255)),
    ("zhu2018nmos", "vtc_25C", (0, 5, 0, None), (0, 0, 255)),
    ("zhu2018nmos", "vtc_300C", (0, 5, 0, None), (255, 0, 0)),
)


def frame(dark, box):
    """Return the positions of the four lines of the frame, near the box of the settings."""
    left, top, right, bottom = (int(v * ZOOM) for v in box)
    margin = 6 * ZOOM
    result = []
    for low, axis in ((left, 0), (right, 0), (bottom, 1), (top, 1)):
        area = dark[top:bottom, :] if axis == 0 else dark[:, left:right]
        share = area.mean(axis=axis)[low - margin : low + margin]
        lines = np.nonzero(share > 0.8)[0]
        result.append(lines.mean() + low - margin + 0.5 if len(lines) else None)
    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("pdfs", type=Path, help="directory with the PDFs")
    args = parser.parse_args()
    settings = yaml.safe_load((HERE / "figures.yaml").read_text(encoding="utf-8"))["papers"]
    with open(HERE / "curves.csv", encoding="utf-8", newline="") as file:
        first = list(csv.DictReader(file))
    rows = []
    for paper, name, values, color in SAMPLE:
        panel = next(p for p in settings[paper]["panels"] if p["id"] == name)
        page = pymupdf.open(args.pdfs / settings[paper]["pdf"])[panel["page"] - 1]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), alpha=False)
        image = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, 3).astype(int)
        lines = frame(image.sum(axis=2) < 250, panel["box"])
        ticks = []
        for i, j, key in ((0, 1, "x"), (2, 3, "y")):
            pair = [(lines[k], values[k]) for k in (i, j)]
            if None in (*pair[0], *pair[1]):  # one line has no number: use the tick of figures.yaml
                known = next((p for p in pair if None not in p), None)
                tick = [(p * ZOOM, v) for p, v in panel[key]]
                far = max(tick, key=lambda t: abs(t[1] - known[1])) if known else tick[1]
                pair = [known or tick[0], far]
            ticks.append(pair)
        mask = np.abs(image - color).sum(axis=2) < 120
        points = [(float(r["x"]), float(r["y"])) for r in first
                  if r["paper"] == paper and r["curve"] == name]  # fmt: skip
        spans = [abs(panel[k][1][1] - panel[k][0][1]) for k in "xy"]
        offsets = []
        for point in points:
            place = [
                p0 + (v - v0) * (p1 - p0) / (v1 - v0)
                for v, ((p0, v0), (p1, v1)) in zip(point, ticks, strict=True)
            ]
            x, y = (int(round(v)) for v in place)
            size = 2 * ZOOM
            area = np.argwhere(mask[max(0, y - size) : y + size + 1, x - size : x + size + 1])
            if len(area) < 10:
                continue
            low, high = area.min(axis=0), area.max(axis=0)
            center = (low + high) / 2 + [max(0, y - size), x - size] + 0.5
            new = [
                v0 + (p - p0) * (v1 - v0) / (p1 - p0)
                for p, ((p0, v0), (p1, v1)) in zip(center[::-1], ticks, strict=True)
            ]
            offsets.append([(a - b) / s for a, b, s in zip(new, point, spans, strict=True)])
        middle = np.median(offsets, axis=0)
        spread = np.median(np.abs(np.array(offsets) - middle), axis=0) * 1.48
        rows.append([paper, name, len(offsets), *(f"{v:+.4f}" for v in (*middle, *spread))])
    head = ["paper", "curve", "points", "offset_x", "offset_y", "spread_x", "spread_y"]
    with open(HERE / "readings.csv", "w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([head, *rows])
    for row in [head, *rows]:
        print(*row, sep="  ")
    offsets = np.array([[float(v) for v in r[3:5]] for r in rows])
    print(f"Root mean square of the offsets: {np.sqrt((offsets**2).mean()):.4f} of the axis")


if __name__ == "__main__":
    main()
