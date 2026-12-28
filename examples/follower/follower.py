"""Draw a source follower and write it as a GDS file.

    klayout -b -r examples/follower/follower.py -rd output=build/follower.gds

Copy this file to start a cell of your own. README.md in this directory explains the steps.
"""

import sys
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcells"))
import freegan_pcells as pcells  # noqa: E402

# 1. The sizes in micrometers. wf * nf is the width w in the schematic.
SIZES = {"l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
FOLLOW = {"wf": 18.0, "nf": 2, **SIZES}
SINK = {"wf": 12.0, "nf": 1, **SIZES}
SINK_X = 30.0  # The left side of the sink.


def draw_follower(layout):
    cell = layout.create_cell("follower")

    # 2. Place the transistors. metal_bars gives the metal1 bars of the terminals d, g, and s.
    follow = pcells.metal_bars(**FOLLOW)
    sink = {name: bar.moved(SINK_X, 0.0) for name, bar in pcells.metal_bars(**SINK).items()}
    for device, sizes, x in (("hemt_e", FOLLOW, 0.0), ("hemt_d", SINK, SINK_X)):
        variant = layout.create_cell(device, "FreeGaN", sizes)
        cell.insert(pya.DCellInstArray(variant.cell_index(), pya.DTrans(x, 0.0)))

    # 3. Draw the wires: left, bottom, right, top.
    paint = pcells.Painter(cell)
    wire = follow["s"].right + 2.0
    # The output goes from the source of the follower to the drain of the sink.
    paint.box("metal1", follow["s"].right, follow["s"].bottom, wire, follow["s"].top)
    paint.box("metal1", wire - 2.0, follow["s"].bottom, wire, sink["d"].top)
    paint.box("metal1", wire - 2.0, sink["d"].bottom, sink["d"].left, sink["d"].top)
    # The gate of the sink connects to its source.
    paint.box("metal1", sink["g"].left, sink["g"].bottom, sink["g"].right, sink["s"].top)

    # 4. Put a label on each port. The names must be the names in the schematic.
    labels = cell.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    ports = {"in": follow["g"], "out": follow["s"], "vdd": follow["d"], "gnd": sink["s"]}
    for name, bar in ports.items():
        labels.insert(pya.DText(name, pya.DTrans(bar.center().x, bar.center().y)))
    return cell


if __name__ == "__main__":
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    draw_follower(layout)
    output = globals().get("output", "build/follower.gds")
    layout.write(output)
    print(f"Wrote {output}")
