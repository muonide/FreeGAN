#!/usr/bin/env python3
"""Read the curves of the review from the PDFs. The settings are in figures.yaml.

Save the PDFs in one directory first, with the names that figures.yaml gives.
"""

import argparse
import csv
import io
from pathlib import Path

import numpy as np
import pymupdf
import yaml
from PIL import Image

HERE = Path(__file__).resolve().parent


def scale(ticks, position, log=False):
    """Convert a position into a value. Two ticks define the axis."""
    (p0, v0), (p1, v1) = ticks
    if log:
        v0, v1 = np.log10(v0), np.log10(v1)
    value = v0 + (np.asarray(position, float) - p0) * (v1 - v0) / (p1 - p0)
    return 10**value if log else value


def same_color(a, b):
    if a is None or b is None:
        return a is None and not b
    return b is not None and len(a) == len(b) and max(abs(np.subtract(a, b))) < 0.02


def markers(page, panel):
    """Return the centers of the markers of one kind in a box."""
    kind, line, fill, size, items = panel["marker"]
    left, top, right, bottom = panel["box"]
    centers = {}
    for drawing in page.get_drawings():
        box = drawing["rect"]
        if drawing["type"] != kind or len(drawing["items"]) != items:
            continue
        if not same_color(line, drawing.get("color")) or not same_color(fill, drawing.get("fill")):
            continue
        if abs(box.width - size) > 1.0 or box.height < 0.4 * size:
            continue
        x, y = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
        if left <= x <= right and top <= y <= bottom:
            centers[round(x, 0), round(y, 0)] = (x, y)
    return sorted(centers.values())


def strokes(page, panel):
    """Return the points of the stroked paths of one color in a box.

    A solid curve is one path with many lines. A dashed curve is many paths with one or two lines.
    """
    color, width, low, high = panel["stroke"]
    left, top, right, bottom = panel["box"]
    points = set()
    for drawing in page.get_drawings():
        box = drawing["rect"]
        if drawing["type"] != "s" or not low <= len(drawing["items"]) <= high:
            continue
        if not same_color(color, drawing.get("color")) or abs(drawing["width"] - width) > 0.1:
            continue
        if left <= box.x0 and box.x1 <= right and top <= box.y0 and box.y1 <= bottom:
            for item in drawing["items"]:
                points.update((p.x, p.y) for p in item[1:3] if item[0] == "l")
    return sorted(points)


def follow(image, panel):
    """Follow a curve by its color, from a start point, in both directions."""
    rows = panel.get("scan") == "rows"
    if rows:
        image = image.transpose(1, 0, 2)
    *color, limit = panel["color"]
    mask = np.abs(image.astype(int) - color).sum(axis=2) < limit
    start_x, start_y = panel["start"]
    first, last = panel["range"]
    points = {}
    for step in (1, -1):
        row, slope, x = float(start_y), 0.0, int(start_x)
        while first <= x <= last:
            guess = row + slope
            top = max(0, int(guess - 9))
            hits = np.nonzero(mask[top : int(guess + 10), x])[0]
            if len(hits) >= 2:
                new = hits.mean() + top
                slope = 0.7 * slope + 0.3 * np.clip(new - row, -8, 8)
                row = new
                points[x] = row
            x += step
    result = sorted(points.items())
    return [(y, x) for x, y in result] if rows else result


def read(document, panel):
    page = document[panel["page"] - 1]
    if "image" in panel:
        data = document.extract_image(page.get_images(full=True)[panel["image"]][0])["image"]
        raw = follow(np.asarray(Image.open(io.BytesIO(data)).convert("RGB")), panel)
    elif "stroke" in panel:
        raw = strokes(page, panel)
    else:
        raw = markers(page, panel)
    raw = np.array(raw)
    x = scale(panel["x"], raw[:, 0])
    y = scale(panel["y"], raw[:, 1], panel.get("log", False))
    if panel.get("skip"):  # legend symbols inside the box: ranges of x and y to leave out
        for x0, x1, y0, y1 in panel["skip"]:
            keep = ~((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
            x, y = x[keep], y[keep]
    return x, y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", type=Path, help="directory with the PDFs")
    args = parser.parse_args()
    settings = yaml.safe_load((HERE / "figures.yaml").read_text())["papers"]
    with open(HERE / "curves.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["paper", "curve", "x", "y"])
        for paper, entry in settings.items():
            document = pymupdf.open(args.pdfs / entry["pdf"])
            for panel in entry["panels"]:
                x, y = read(document, panel)
                keep = slice(None, None, max(1, len(x) // 120))
                for a, b in zip(x[keep], y[keep], strict=True):
                    writer.writerow([paper, panel["id"], f"{a:.4g}", f"{b:.4g}"])
                print(f"{paper} {panel['id']}: {len(x)} points, y {min(y):.3g} to {max(y):.3g}")


if __name__ == "__main__":
    main()
