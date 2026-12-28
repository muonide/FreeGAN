"""Draw a low-pass filter with bond pads, and write it as a GDS file.

klayout -b -r examples/rc_filter/rc_filter.py -rd output=build/rc_filter.gds
"""

import sys
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcells"))
import freegan_pcells as pcells  # noqa: E402

RESISTOR = {"w": 5.0, "l": 106.7}
CAPACITOR = {"w": 57.5, "l": 58.0}
PAD = 90.0  # The metal of a pad: an opening of 80 um, and 5 um on each side.
PADS = {"in": 0.0, "out": 130.0, "gnd": 260.0}  # The left side of each pad.
DEVICES_Y = 110.0


def draw_rc_filter(layout):
    cell = layout.create_cell("rc_filter")

    def place(name, sizes, x, y):
        variant = layout.create_cell(name, "FreeGaN", sizes)
        cell.insert(pya.DCellInstArray(variant.cell_index(), pya.DTrans(x, y)))

    for x in PADS.values():
        place("pad", {"size": 80.0}, x, 0.0)
    place("res_2deg", RESISTOR, 44.0, DEVICES_Y)
    place("cap_mim", CAPACITOR, 160.0, DEVICES_Y)
    ends = pcells.resistor_bars(**RESISTOR)
    ends = {name: bar.moved(44.0, DEVICES_Y) for name, bar in ends.items()}
    plates = pcells.capacitor_bars(**CAPACITOR)
    plates = {name: bar.moved(160.0, DEVICES_Y) for name, bar in plates.items()}

    paint = pcells.Painter(cell)
    # The two ends of the resistor go down to the pads of the input and the output.
    for bar in ends.values():
        paint.box("metal1", bar.left, PAD, bar.right, bar.bottom)
    # The top plate is on metal2, and a pad has metal2 too. This wire crosses the bottom plate.
    top = plates["p"]
    paint.box("metal2", top.left + 5, PAD, top.left + 15, top.bottom)
    # The bottom plate goes to the ground pad on metal1.
    bottom = plates["n"]
    ground = PADS["gnd"]
    paint.box("metal1", bottom.right, bottom.bottom, ground + 10, bottom.bottom + 10)
    paint.box("metal1", ground, PAD, ground + 10, bottom.bottom + 10)

    labels = cell.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    for name, x in PADS.items():
        labels.insert(pya.DText(name, pya.DTrans(x + PAD / 2, PAD / 2)))
    return cell


if __name__ == "__main__":
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    draw_rc_filter(layout)
    output = globals().get("output", "build/rc_filter.gds")
    layout.write(output)
    print(f"Wrote {output}")
