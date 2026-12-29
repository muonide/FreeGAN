"""Draw the standard cells, and write a GDS file and a schematic.

    klayout -b -r libs/stdcell/draw_cells.py -rd output=libs/stdcell/freegan_stdcell.gds

The gates of a cell stand side by side:

    ======================  supply rail (metal1)
       load    load          d-mode HEMTs
      switch  switch         e-mode HEMTs. Between two of them there is a gap for one metal2 wire.
    ======================  ground rail (metal1)
      -------  -------       wires between the gates (metal1), only in cells with several gates

Metal2 brings the inputs and the output of each gate down to the wires.
"""

import sys
from pathlib import Path

import pya

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "pcells"), str(ROOT / "examples" / "inverter")]
import cells as library  # noqa: E402
import freegan_pcells as pcells  # noqa: E402
import inverter  # noqa: E402

RULES = pcells.RULES
FIT = {"l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
SPACE = 0.5  # Space between two metal shapes
WIRE = 1.1  # Width of a wire. A via with its enclosure fits in it.
GAP = 2 * SPACE + WIRE  # Space between two transistors, with room for one wire
RAIL = 5.0  # Width of the supply rail and the ground rail
PITCH = WIRE + SPACE  # Distance between the centers of two wires


def via(paint, x, y):
    """Connect metal1 and metal2 at one point."""
    for layer, half in (("metal1", WIRE / 2), ("metal2", WIRE / 2), ("via1", RULES["V1.1"] / 2)):
        paint.box(layer, x - half, y - half, x + half, y + half)


class Row:
    """Draw the gates of one cell in a row, and remember where each net needs a wire."""

    def __init__(self, layout, cell):
        self.layout = layout
        self.cell = layout.create_cell(cell.name)
        self.paint = pcells.Painter(self.cell)
        self.pins = []  # (net, x, y): the places where metal2 can start
        self.taps = []  # x of each gate, for the resistance of the rails
        self.spec = cell
        self.right = 0.0
        self.load_y = None

    def device(self, name, size, x, y=0.0):
        """Place one transistor, and return its metal bars."""
        sizes = {"wf": size[0], "nf": size[1], **FIT}
        variant = self.layout.create_cell(name, "FreeGAN", sizes)
        self.cell.insert(pya.DCellInstArray(variant.cell_index(), pya.DTrans(x, y)))
        bars = pcells.metal_bars(**sizes)
        return {key: box.moved(x, y) for key, box in bars.items()}

    def gate(self, gate):
        """Draw one gate at the right end of the row."""
        metal = self.paint.box
        start = self.right + (GAP if self.right else 0.0)
        x = start
        # Reverse the last stack, so that the switches at the output stand side by side.
        order = []
        for i, stack in enumerate(gate.stacks):
            parts = [(i, j) for j in range(len(stack))]
            order += parts[::-1] if i == len(gate.stacks) - 1 and i > 0 else parts
        placed = []
        for i, j in order:
            bars = self.device("hemt_e", gate.switch, x)
            placed.append((i, j, bars))
            self.pins.append(
                (gate.stacks[i][j], pcells.snap(bars["g"].center().x), bars["g"].center().y)
            )
            if j == 0:  # The source goes to the ground rail.
                metal("metal1", x, self.rail_top, x + 2.0, bars["s"].top)
            x = pcells.snap(x + bars["s"].width() + GAP)
        self.right = pcells.snap(x - GAP)

        # Connect the two switches of each stack in the gap between them.
        for (i, _, one), (k, _, two) in zip(placed, placed[1:], strict=False):
            if i == k:
                lower, upper = (one, two) if one is self.lowest(placed, i) else (two, one)
                middle = pcells.snap((one["s"].right + two["s"].left) / 2)
                for bar in (lower["d"], upper["s"]):
                    y = pcells.snap(bar.center().y)
                    metal("metal1", min(middle, bar.right), y - WIRE / 2,
                          max(middle, bar.left), y + WIRE / 2)  # fmt: skip
                    via(self.paint, middle, y)
                low, high = upper["s"].center().y, lower["d"].center().y
                metal("metal2", middle - WIRE / 2, low, middle + WIRE / 2, high)

        # Join the drains at the output. The load stands on the first one.
        outputs = [bars["d"] for i, j, bars in placed if j == len(gate.stacks[i]) - 1]
        metal("metal1", outputs[0].left, outputs[0].bottom, outputs[-1].right, outputs[0].top)
        out_x = pcells.snap(outputs[0].right + GAP / 2)
        out_y = pcells.snap(outputs[0].center().y)
        self.pins.append((gate.out, out_x, out_y))

        load = pcells.metal_bars(wf=gate.load[0], nf=gate.load[1], **FIT)
        load_y = pcells.snap(outputs[0].top - load["g"].bottom)
        load = self.device("hemt_d", gate.load, outputs[0].left, load_y)
        metal("metal1", load["g"].left, load["g"].bottom, load["g"].right, load["s"].top)
        self.supply_bottom = load["d"].bottom
        self.right = max(self.right, pcells.snap(load["d"].right))
        self.taps.append(pcells.snap(outputs[0].left + load["d"].width() / 2))

    @staticmethod
    def lowest(placed, stack):
        return next(bars for i, j, bars in placed if (i, j) == (stack, 0))

    def draw(self):
        """Draw the cell, and return {net: y of its wire} for the wires below the row."""
        first = pcells.metal_bars(wf=18.0, nf=1, **FIT)
        self.rail_top = pcells.snap(first["g"].bottom - SPACE)
        for gate in self.spec.gates:
            self.gate(gate)
        self.right = pcells.snap(self.right + GAP)
        left = -GAP / 2
        self.left, self.right = pcells.snap(left), pcells.snap(self.right - GAP / 2)
        rail_bottom = self.rail_top - RAIL
        self.rails = {
            "gnd": pya.DBox(self.left, rail_bottom, self.right, self.rail_top),
            "vdd": pya.DBox(self.left, self.supply_bottom, self.right, self.supply_bottom + RAIL),
        }
        for box in self.rails.values():
            self.paint.box("metal1", box.left, box.bottom, box.right, box.top)
        tracks = self.wires(rail_bottom) if len(self.spec.gates) > 1 else {}
        self.label(tracks)
        box = self.cell.dbbox()
        self.paint.box("boundary", box.left, box.bottom, box.right, box.top)
        return tracks

    def wires(self, rail_bottom):
        """Give each net a wire below the ground rail. Nets that do not overlap share a line."""
        spans = {}
        for net, x, _ in self.pins:
            low, high = spans.get(net, (x, x))
            spans[net] = min(low, x), max(high, x)
        ports = {*self.spec.inputs, *self.spec.outputs}
        for net, (low, high) in spans.items():
            low = self.left + WIRE / 2 if net in self.spec.left else low
            high = self.right - WIRE / 2 if net in self.spec.right else high
            spans[net] = low, high
        ends, lines = [], {}
        for net, (low, high) in sorted(spans.items(), key=lambda item: item[1]):
            if low == high and net not in ports:
                raise RuntimeError(f"{net} has only one pin")
            line = next((i for i, end in enumerate(ends) if end + PITCH <= low), len(ends))
            ends[line : line + 1] = [high]
            lines[net] = line
        tracks = {}
        for net, line in lines.items():
            y = pcells.snap(rail_bottom - SPACE - WIRE / 2 - line * PITCH)
            low, high = spans[net]
            self.paint.box("metal1", low - WIRE / 2, y - WIRE / 2, high + WIRE / 2, y + WIRE / 2)
            tracks[net] = y
        for net, x, y in self.pins:
            self.pin(x, y, net in {gate.out for gate in self.spec.gates})
            self.paint.box("metal2", x - WIRE / 2, tracks[net], x + WIRE / 2, y)
            via(self.paint, x, tracks[net])
        return tracks

    def pin(self, x, y, output):
        """Put a via on a gate bar, or beside the drain bar of an output."""
        via(self.paint, x, y)
        if output and y > 0:
            self.paint.box("metal1", x - GAP / 2, y - WIRE / 2, x, y + WIRE / 2)

    def label(self, tracks):
        """Name the pins of the cell."""
        texts = self.cell.shapes(self.layout.layer(pcells.LAYERS["metal1_label"]))
        places = {net: box.center() for net, box in self.rails.items()}
        for net in (*self.spec.inputs, *self.spec.outputs):
            x, y = next((x, y) for name, x, y in self.pins if name == net)
            on_bar = x if y < 0 else x - GAP
            places[net] = pya.DPoint(x, tracks[net]) if tracks else pya.DPoint(on_bar, y)
        for text, point in places.items():
            texts.insert(pya.DText(text, pya.DTrans(point.x, point.y)))


def make_layout(specs):
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    for spec in specs:
        Row(layout, spec).draw()
    return layout


if __name__ == "__main__":
    output = Path(globals().get("output", str(HERE / "freegan_stdcell.gds")))
    layout = make_layout(library.CELLS)
    inverter.write_gds(layout, output)
    text = "* FreeGAN standard cells. Made by draw_cells.py. Do not edit this file.\n"
    text += "\n".join(library.netlist(cell) for cell in library.CELLS)
    output.with_suffix(".cir").write_text(text, encoding="utf-8")
    # LVS and the wire extraction need one file for each cell.
    folder = globals().get("folder")
    for spec in (*library.CELLS, *library.PUBLISHED, library.FULL_ADDER) if folder else ():
        one = make_layout([spec])
        inverter.write_gds(one, Path(folder) / f"{spec.name}.gds")
        path = Path(folder) / f"{spec.name}.cir"
        box = one.cell(spec.name).dbbox()
        area = f"* area {spec.name} {box.width() * box.height():.1f} um2\n"
        path.write_text(area + library.netlist(spec), encoding="utf-8")
    print(f"Wrote {output}")
