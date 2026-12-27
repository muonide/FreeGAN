"""Draw the gate driver and the power stage, and write a GDS file and a schematic.

    klayout -b -r libs/power/gate_driver.py

The GDS file has two cells. "gate_driver" is the driver alone. "power_stage" adds the 100 V
transistor, on the same chip:

        ==============================  drain bar of hemt_p
        |  20 fingers of hemt_p, 1 mm |
        ==============================  source bar -----+
        ------------------------------  gate bar        |
     vdr ========  load 2       |                       |
     vdd ==  load 1             | out                   | ground
             switch 1  switch 2-+                       |
     gnd ===============================================+

Each stage of the driver is an inverter, like examples/inverter/. Its load stands on its switch.
"""

import sys
from pathlib import Path

import pya

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "pcells"), str(ROOT / "examples" / "inverter")]
import freegan_pcells as pcells  # noqa: E402
import inverter  # noqa: E402

# (width of one finger in um, number of fingers). The first stage is the logic cell inv_x1.
# In the second stage, the load sets how fast the power transistor turns on. The switch is eight
# times wider, because it must hold the gate down while the drain voltage rises.
SWITCH_1, LOAD_1 = (18.0, 1), (6.0, 1)
SWITCH_2, LOAD_2 = (18.0, 16), (18.0, 2)
LOGIC = {"l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
POWER = {"wf": 50.0, "nf": 20, "l": 1.3, "lgs": 0.75, "lgd": 4.0, "wbar": 20.0}

SPACE = 0.5  # Space between two metal shapes
WIRE = 1.1  # Width of a signal wire. A via with its enclosure fits in it.
RAIL = 5.0  # Width of the supply lines, the ground line, and the output
GAP = 2 * SPACE + WIRE  # Space between the two stages, with room for one wire


class Drawing:
    """One cell, with functions to place transistors, wires, and names."""

    def __init__(self, layout, name):
        self.layout = layout
        self.cell = layout.create_cell(name)
        self.paint = pcells.Painter(self.cell)

    def transistor(self, device, sizes, x, y):
        """Place one transistor, and return its metal bars."""
        variant = self.layout.create_cell(device, "FreeGaN", sizes)
        self.cell.insert(pya.DCellInstArray(variant.cell_index(), pya.DTrans(x, y)))
        bars = pcells.metal_bars(**sizes, power=device == "hemt_p")
        return {name: box.moved(x, y) for name, box in bars.items()}

    def metal(self, left, bottom, right, top, layer="metal1"):
        self.paint.box(layer, *(pcells.snap(value) for value in (left, bottom, right, top)))

    def via(self, x, y):
        self.metal(x - WIRE / 2, y - WIRE / 2, x + WIRE / 2, y + WIRE / 2)
        self.metal(x - WIRE / 2, y - WIRE / 2, x + WIRE / 2, y + WIRE / 2, "metal2")
        hole = pcells.RULES["V1.1"] / 2
        self.metal(x - hole, y - hole, x + hole, y + hole, "via1")

    def name(self, text, x, y, layer="metal1_label"):
        shapes = self.cell.shapes(self.layout.layer(pcells.LAYERS[layer]))
        shapes.insert(pya.DText(text, pya.DTrans(pcells.snap(x), pcells.snap(y))))

    def outline(self):
        box = self.cell.dbbox()
        self.metal(box.left, box.bottom, box.right, box.top, "boundary")


def draw_driver(layout):
    """Draw the driver. Return its cell, and the places that the power stage connects to."""
    draw = Drawing(layout, "gate_driver")
    metal = draw.metal

    def stage(x, switch, load):
        """Draw one inverter. The gate bar of the load lies on the drain bar of the switch."""
        low = draw.transistor("hemt_e", {"wf": switch[0], "nf": switch[1], **LOGIC}, x, 0.0)
        sizes = {"wf": load[0], "nf": load[1], **LOGIC}
        y = pcells.snap(low["d"].top - pcells.metal_bars(**sizes)["g"].bottom)
        high = draw.transistor("hemt_d", sizes, x, y)
        # Connect the gate of the load to its source.
        metal(high["g"].left, high["g"].bottom, high["g"].right, high["s"].top)
        return low, high

    low_1, high_1 = stage(0.0, SWITCH_1, LOAD_1)
    low_2, high_2 = stage(low_1["s"].right + GAP, SWITCH_2, LOAD_2)

    # The output of the first stage goes down between the stages, to the gate of the second one.
    x = low_1["s"].right + GAP / 2
    y = low_2["g"].center().y
    metal(low_1["d"].left, low_1["d"].bottom, x + WIRE / 2, low_1["d"].top)
    metal(x - WIRE / 2, y - WIRE / 2, x + WIRE / 2, low_1["d"].top)
    metal(x - WIRE / 2, y - WIRE / 2, low_2["g"].left + 1, y + WIRE / 2)
    draw.name("n1", x, low_1["d"].center().y)

    # The ground line is below the gate bars. The outer sources go down to it.
    left = -RAIL - GAP
    ground = pya.DBox(left, low_1["g"].bottom - SPACE - RAIL, low_2["s"].right,
                      low_1["g"].bottom - SPACE)  # fmt: skip
    metal(ground.left, ground.bottom, ground.right, ground.top)
    metal(low_1["s"].left, ground.top, low_1["s"].left + 2, low_1["s"].top)
    metal(low_2["s"].right - 2, ground.top, low_2["s"].right, low_2["s"].top)
    draw.name("gnd", left + 1, ground.center().y)

    # Each stage has its own supply, and both lines come from the left.
    for name, bar in (("vdd", high_1["d"]), ("vdr", high_2["d"])):
        metal(left, bar.bottom, bar.right, bar.bottom + RAIL)
        draw.name(name, left + 1, bar.bottom + RAIL / 2)

    # Metal2 brings the input over the ground line.
    x, y = low_1["g"].center().x, low_1["g"].center().y
    end = ground.bottom - SPACE - WIRE / 2
    draw.via(x, y)
    draw.via(x, end)
    metal(x - WIRE / 2, end, x + WIRE / 2, y, "metal2")
    draw.name("in", x, end)

    # The output leaves at the right side.
    out = pya.DBox(low_2["d"].right - 2, low_2["d"].bottom, low_2["d"].right + RAIL,
                   low_2["d"].bottom + RAIL)  # fmt: skip
    metal(low_2["d"].left, low_2["d"].bottom, out.right, low_2["d"].top)
    metal(low_2["d"].right + SPACE, out.bottom, out.right, out.top)
    draw.name("out", out.right - 1, out.bottom + 1)
    draw.outline()
    return draw.cell, {"out": out, "gnd": ground, "top": high_2["d"].bottom + RAIL}


def draw_power_stage(layout):
    """Draw the driver and the 100 V transistor above it."""
    driver, places = draw_driver(layout)
    draw = Drawing(layout, "power_stage")
    draw.cell.insert(pya.DCellInstArray(driver.cell_index(), pya.DTrans()))

    # The gate line of the power transistor runs along its whole gate bar.
    bars = pcells.metal_bars(**POWER, power=True)
    y = pcells.snap(places["top"] + 2 * SPACE + RAIL - bars["g"].bottom)
    bars = draw.transistor("hemt_p", POWER, 0.0, y)
    gate, source, out = bars["g"], bars["s"], places["out"]
    draw.metal(gate.left, gate.bottom - RAIL, gate.right, gate.top)
    draw.metal(out.right - RAIL + SPACE, out.bottom, out.right, gate.top)
    draw.name("out", gate.left + 1, gate.bottom - 1)

    # The ground of the driver joins the source at the right end of the source bar.
    left, right = gate.right + SPACE, source.right + POWER["wbar"]
    draw.metal(places["gnd"].left, places["gnd"].bottom, right, places["gnd"].top)
    draw.metal(left, places["gnd"].bottom, right, source.top)
    draw.metal(source.left, source.bottom, right, source.top)
    draw.name("gnd", right - 1, source.center().y)
    draw.name("drain", bars["d"].center().x, bars["d"].center().y)
    for shape in driver.shapes(layout.layer(pcells.LAYERS["metal1_label"])).each():
        if shape.text_string in ("in", "vdd", "vdr"):
            draw.name(shape.text_string, shape.dtext.x, shape.dtext.y)
    draw.outline()
    return draw.cell


def netlist():
    """Return the schematic of both cells."""

    def line(name, nets, device, wf, nf, sizes="l=2u lgs=2u lgd=2u"):
        return f"X{name} {nets} sub {device} w={wf * nf:g}u {sizes} nf={nf}"

    power = f"l={POWER['l']:g}u lgs={POWER['lgs']:g}u lgd={POWER['lgd']:g}u"
    return "\n".join([
        "* Gate driver and power stage. Made by gate_driver.py. Do not edit this file.",
        "* vdd is the 5 V supply of the logic, and vdr is the 6.5 V supply of the driver.",
        ".subckt gate_driver in out vdd vdr gnd sub",
        line("switch1", "n1 in gnd", "hemt_e", *SWITCH_1),
        line("load1", "vdd n1 n1", "hemt_d", *LOAD_1),
        line("switch2", "out n1 gnd", "hemt_e", *SWITCH_2),
        line("load2", "vdr out out", "hemt_d", *LOAD_2),
        ".ends",
        "",
        ".subckt power_stage in drain out vdd vdr gnd sub",
        "Xdriver in out vdd vdr gnd sub gate_driver",
        line("power", "drain out gnd", "hemt_p", POWER["wf"], POWER["nf"], power),
        ".ends",
        "",
    ])  # fmt: skip


if __name__ == "__main__":
    output = Path(globals().get("output", str(HERE / "gate_driver.gds")))
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    draw_power_stage(layout)
    inverter.write_gds(layout, output)
    output.with_suffix(".cir").write_text(netlist(), encoding="utf-8")
    # The wire extraction needs the driver alone.
    if "driver" in globals():
        alone = pya.Layout()
        alone.dbu = pcells.DBU
        draw_driver(alone)
        inverter.write_gds(alone, globals()["driver"])
    print(f"Wrote {output}")
