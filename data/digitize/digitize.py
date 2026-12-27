#!/usr/bin/env python3
"""Extract curves from published figures. The settings are in settings.yaml.

The tool reads these types of figure:

- vector: the PDF holds the curve as a line path. The tool reads the points of the path.
- vector_markers: the PDF holds the points as round markers or diamonds. The tool reads their
  centers. If several curves have markers at the same x values, rank tells them apart.
- markers: the settings give the centers of the markers in an image.
- raster: the PDF holds the curve as an image. The tool follows the curve by its color.
  A guide (a few rough points on the curve) tells it which curve to follow.

The tool downloads the papers from the PMC Open Access dataset and from MIT.
It does not store figures.
"""

import argparse
import csv
import hashlib
import io
import math
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pymupdf
import yaml
from PIL import Image

HERE = Path(__file__).resolve().parent


def get_pdf(paper, cache):
    """Return the path of the PDF. Download it if it is not in the cache."""
    path = cache / f"{paper['name']}.pdf"
    if not path.is_file():
        if paper.get("manual"):
            raise SystemExit(f"Download {paper['url']} with a browser, and save it as {path}")
        cache.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(paper["url"], timeout=60) as reply:
            path.write_bytes(reply.read())
    # Some publishers write the time of the download into the file, so its MD5 sum always differs.
    if "md5" in paper and hashlib.md5(path.read_bytes()).hexdigest() != paper["md5"]:
        raise SystemExit(f"{path}: the MD5 sum differs from settings.yaml")
    return path


class Axis:
    """Convert between a position in the figure and a value. Two ticks define the axis."""

    def __init__(self, ticks, log=False):
        (self.pos0, value0), (pos1, value1) = ticks
        self.log = log
        self.value0 = math.log10(value0) if log else value0
        end = math.log10(value1) if log else value1
        self.slope = (end - self.value0) / (pos1 - self.pos0)

    def value(self, position):
        value = self.value0 + (np.asarray(position, float) - self.pos0) * self.slope
        return 10**value if self.log else value

    def position(self, value):
        value = np.log10(value) if self.log else np.asarray(value, float)
        return self.pos0 + (value - self.value0) / self.slope


def vector_points(page, index):
    """Return the points of the drawing with this number on the page."""
    points = []
    for item in page.get_drawings()[index]["items"]:
        if item[0] == "l":
            new = [(p.x, p.y) for p in item[1:3]]
        elif item[0] == "c":  # a Bezier curve with four control points
            t = np.linspace(0, 1, 101)[:, None]
            a, b, c, d = (np.array([p.x, p.y]) for p in item[1:5])
            curve = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t**2 * c + t**3 * d
            new = [(float(x), float(y)) for x, y in curve]
        else:
            raise SystemExit(f"drawing {index}: expected lines and Bezier curves only")
        points += new[1:] if points and points[-1] == new[0] else new
    return np.array(points)


def marker_centers(page, curve):
    """Return the centers of the round markers or diamonds in a box of the page."""
    left, top, right, bottom = curve["box"]
    centers = set()
    for drawing in page.get_drawings():
        box = drawing["rect"]
        four_sides = drawing["type"] == curve.get("marker", "fs") and len(drawing["items"]) == 4
        if not four_sides or abs(box.width - curve["size"]) > 0.3:
            continue
        x, y = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
        if left <= x <= right and top <= y <= bottom:
            centers.add((round(x, 2), round(y, 2)))
    if "rank" in curve:
        return ranked(sorted(centers), *curve["rank"])
    return sorted(centers)


def ranked(centers, rank, count):
    """Return one of several curves with markers at the same x values. Rank 1 is the top curve.

    Leave out each x value that does not have one marker for each curve.
    """
    columns = []
    for center in centers:
        if columns and center[0] - columns[-1][0][0] < 0.25:
            columns[-1].append(center)
        else:
            columns.append([center])
    full = [sorted(column, key=lambda c: c[1]) for column in columns if len(column) == count]
    return [column[rank - 1] for column in full]


def color_mask(image, color):
    """Return the pixels that belong to a curve of this color."""
    red, green, blue = (image[:, :, i].astype(int) for i in range(3))
    if color == "black":
        return image.max(axis=2) < 110
    if color == "blue":
        return (blue - np.maximum(red, green)) > 80
    if color == "steel":
        return (blue - red) > 90
    if color == "dark_red":
        return (red > 110) & (red < 165) & (np.maximum(green, blue) < 45)
    if color == "red":
        return (red - np.maximum(green, blue)) > 80
    if color == "green":
        return (green - np.maximum(red, blue)) > 50
    if color == "purple":
        return ((blue - red) > 40) & ((red - green) > 25)
    if color == "magenta":
        return (np.minimum(red, blue) - green) > 80
    raise SystemExit(f"unknown color: {color}")


def trace(image, curve, x_axis, y_axis):
    """Follow one curve in an image. Return the points (x, y) in the units of the axes."""
    if curve.get("scan") == "rows":  # For a steep curve: the grid is on the y axis.
        turned = {k: v for k, v in curve.items() if k != "scan"}
        turned["guide"] = [[y, x] for x, y in curve["guide"]]
        points = trace(image.transpose(1, 0, 2), turned, y_axis, x_axis)
        return [(x, y) for y, x in points]
    mask = color_mask(image, curve["color"])
    guide = np.array(curve["guide"], float)
    guide = guide[np.argsort(x_axis.position(guide[:, 0]))]
    guide_x = x_axis.position(guide[:, 0])
    guide_y = y_axis.position(guide[:, 1])
    start, stop, step = curve["grid"]
    tolerance = curve.get("tolerance", 5)
    half = curve.get("half_width", 1.5)
    points = []
    grid = np.arange(start, stop + step / 2, step)
    for x in 10**grid if x_axis.log else grid:  # on a logarithmic axis, the grid is in decades
        column = float(x_axis.position(x))
        row = float(np.interp(column, guide_x, guide_y))
        first = max(0, math.ceil(column - half))
        window = mask[:, first : math.floor(column + half) + 1]
        rows, columns = np.nonzero(window)
        for _ in range(4):  # move the window to the center of the curve
            near = abs(rows - row) <= tolerance
            if near.sum() < curve.get("min_pixels", 2):
                break
            row = rows[near].mean()
        else:
            offset = columns[near].mean() + first - column
            if abs(offset) <= half / 2:  # skip a point if the line has a gap here
                x = float(f"{x:.6g}") if x_axis.log else round(float(x), 6)
                points.append((x, float(y_axis.value(row))))
    return points


def make_axes(panel):
    return (
        Axis(panel["x_ticks"], panel.get("x_log", False)),
        Axis(panel["y_ticks"], panel.get("y_log", False)),
    )


def read_panel(document, panel):
    """Return a list of (curve, points) for one panel of a figure."""
    x_axis, y_axis = make_axes(panel)
    page = document[panel["page"] - 1]
    result = []
    if panel["type"] == "markers":
        # The settings give the center of each marker, in pixels.
        for curve in panel["curves"]:
            raw = np.array(curve["pixels"], float)
            points = list(zip(x_axis.value(raw[:, 0]), y_axis.value(raw[:, 1]), strict=True))
            result.append((curve, points))
        return result
    if panel["type"] == "vector_markers":
        for curve in panel["curves"]:
            points = marker_centers(page, curve)
            result.append((curve, [(x_axis.value(x), y_axis.value(y)) for x, y in points]))
        return result
    if panel["type"] == "vector":
        for curve in panel["curves"]:
            raw = vector_points(page, curve["drawing"])
            points = list(zip(x_axis.value(raw[:, 0]), y_axis.value(raw[:, 1]), strict=True))
            result.append((curve, points))
        return result
    data = document.extract_image(page.get_images(full=True)[panel["image"]][0])["image"]
    image = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
    for curve in panel["curves"]:
        result.append((curve, trace(image, curve, x_axis, y_axis)))
    return result


def select(points, panel, curve):
    """Keep the points in the wanted range, on the wanted grid."""
    low, high = curve.get("range", panel.get("range", (-math.inf, math.inf)))
    floor = curve.get("y_min", panel.get("y_min", -math.inf))
    ceiling = curve.get("y_max", panel.get("y_max", math.inf))
    points = [(x, y) for x, y in points if low <= x <= high and floor <= y <= ceiling]
    for start, stop in curve.get("skip", []):
        points = [(x, y) for x, y in points if not start < x < stop]
    thin = panel.get("thin")
    if thin and points:
        xs = np.array([x for x, _ in points])
        grid = np.arange(math.ceil(xs.min() / thin), math.floor(xs.max() / thin) + 1) * thin
        points = [points[i] for i in sorted({int(abs(xs - g).argmin()) for g in grid})]
    return points


def number(value):
    text = f"{value:.4g}"
    return "0" if float(text) == 0 else text


def run(settings, cache):
    """Return the rows of every output file."""
    files = {name: [columns] for name, columns in settings["files"].items()}
    for paper in settings["papers"]:
        document = pymupdf.open(get_pdf(paper, cache))
        for panel in paper["panels"]:
            columns = settings["files"][panel["file"]]
            for curve, points in read_panel(document, panel):
                fixed = {**panel.get("set", {}), **curve.get("set", {})}
                for x, y in select(points, panel, curve):
                    row = dict(fixed, curve_id=curve["id"])
                    row[panel["x"]] = number(x)
                    row[panel["y"]] = number(y * panel["y_scale"])
                    files[panel["file"]].append([row.get(name, "") for name in columns])
    return files


def main():
    parser = argparse.ArgumentParser(description="Extract the curves in data/curves/ again.")
    parser.add_argument(
        "--cache",
        type=Path,
        default=Path.home() / ".cache/freegan-papers",
        help="folder for the downloaded papers (default: ~/.cache/freegan-papers)",
    )
    parser.add_argument(
        "--check", action="store_true", help="compare with the stored files and write nothing"
    )
    args = parser.parse_args()
    settings = yaml.safe_load((HERE / "settings.yaml").read_text(encoding="utf-8"))
    changed = False
    for name, rows in run(settings, args.cache).items():
        text = io.StringIO()
        csv.writer(text, lineterminator="\n").writerows(rows)
        path = HERE.parent / "curves" / name
        if args.check:
            same = path.is_file() and path.read_text(encoding="utf-8") == text.getvalue()
            print(f"{name}: {'same' if same else 'DIFFERENT'}")
            changed |= not same
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text.getvalue(), encoding="utf-8")
            print(f"{name}: {len(rows) - 1} points")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
