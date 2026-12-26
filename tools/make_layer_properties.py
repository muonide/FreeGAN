#!/usr/bin/env python3
"""Write tech/freegan.lyp, the layer colors and names for KLayout, from tech/layermap.csv."""

import argparse
import csv
import sys
from pathlib import Path
from xml.sax.saxutils import escape

TECH = Path(__file__).resolve().parents[1] / "tech"

# KLayout fill patterns. Holes are solid, markers are empty, and the rest has thin lines.
SOLID, EMPTY, LINES = "I0", "I1", "I5"


def layer_properties(rows):
    """Return the text of the .lyp file."""
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<layer-properties>"]
    # KLayout draws the last layer on top. The used layers come first in the list.
    for row in sorted(rows, key=lambda row: row["status"] != "used"):
        name = row["name"]
        pattern = LINES
        if name.startswith(("contact", "via")):
            pattern = SOLID
        elif name.endswith("_mark") or name in ("boundary", "voltage_class", "no_fill"):
            pattern = EMPTY
        lines += [
            " <properties>",
            f"  <frame-color>{row['color']}</frame-color>",
            f"  <fill-color>{row['color']}</fill-color>",
            f"  <dither-pattern>{pattern}</dither-pattern>",
            f"  <visible>{str(row['status'] == 'used').lower()}</visible>",
            f"  <name>{escape(name)}</name>",
            f"  <source>{row['gds']}/{row['datatype']}@1</source>",
            " </properties>",
        ]
    return "\n".join([*lines, "</layer-properties>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="only check that the file is current")
    args = parser.parse_args()
    with open(TECH / "layermap.csv", encoding="utf-8", newline="") as file:
        text = layer_properties(list(csv.DictReader(file)))
    output = TECH / "freegan.lyp"
    if not args.check:
        output.write_text(text, encoding="utf-8")
    elif not output.exists() or output.read_text(encoding="utf-8") != text:
        print("tech/freegan.lyp is out of date. Run tools/make_layer_properties.py.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
