"""Draw the FreeGaN inverter and write it as a GDS file.

    klayout -b -r examples/inverter/inverter.py -rd output=inverter.gds

The switch is at the bottom and the load is at the top. The gate bar of the load lies directly
on the drain bar of the switch, and both are the output. All wires are on metal1.
"""

import sys
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcells"))
import freegan_pcells as pcells  # noqa: E402

SIZES = {"l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
SWITCH = {"wf": 18.0, "nf": 2, **SIZES}
LOAD = {"wf": 12.0, "nf": 1, **SIZES}


def draw_inverter(layout, name="inverter"):
    """Make the inverter cell and return it."""
    cell = layout.create_cell(name)
    paint = pcells.Painter(cell)
    switch = pcells.metal_bars(**SWITCH)
    load = pcells.metal_bars(**LOAD)

    # Put the load above the switch, so that its gate bar touches the drain bar of the switch.
    x = pcells.snap((switch["d"].width() - load["d"].width()) / 2)
    y = pcells.snap(switch["d"].top - load["g"].bottom)
    load = {terminal: box.moved(x, y) for terminal, box in load.items()}
    for device, sizes, place in (
        ("hemt_e", SWITCH, pya.DTrans()),
        ("hemt_d", LOAD, pya.DTrans(x, y)),
    ):
        variant = layout.create_cell(device, "FreeGaN", sizes)
        cell.insert(pya.DCellInstArray(variant.cell_index(), place))

    # Connect the gate of the load to its source.
    paint.box("metal1", load["g"].left, load["g"].bottom, load["g"].right, load["s"].top)

    # Make the supply bar at the top as wide as the cell.
    left, right = switch["s"].left, switch["s"].right
    paint.box("metal1", left, load["d"].bottom, right, load["d"].top)

    names = {"in": switch["g"], "gnd": switch["s"], "out": switch["d"], "vdd": load["d"]}
    labels = cell.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    for text, box in names.items():
        labels.insert(pya.DText(text, pya.DTrans(box.center().x, box.center().y)))

    outline = cell.dbbox()
    paint.box("boundary", outline.left, outline.bottom, outline.right, outline.top)
    return cell


def write_gds(layout, path):
    """Write a GDS file without a date, so that the same layout always gives the same file."""
    options = pya.SaveLayoutOptions()
    options.format = "GDS2"
    options.gds2_write_timestamps = False
    options.write_context_info = False
    layout.write(str(path), options)


if __name__ == "__main__":
    output = globals().get("output", str(Path(__file__).with_name("inverter.gds")))
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    draw_inverter(layout)
    write_gds(layout, output)
    print(f"Wrote {output}")
