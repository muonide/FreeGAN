"""Draw the test layouts for the LVS deck. KLayout runs this script, see run_layout_tests.py.

klayout -b -r tests/layout/make_lvs_cases.py -rd folder=/tmp/lvs
"""

import sys
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcells"))
sys.path.insert(0, str(ROOT / "examples" / "inverter"))
import freegan_pcells as pcells  # noqa: E402
from inverter import draw_inverter  # noqa: E402


def new_layout():
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    return layout


def inverter_with_short():
    """The output touches the ground bar."""
    layout = new_layout()
    cell = draw_inverter(layout)
    pcells.Painter(cell).box("metal1", 4.0, -1.0, 5.0, 19.0)
    return layout


def inverter_with_open():
    """The wire between the gate and the source of the load is missing."""
    layout = new_layout()
    cell = draw_inverter(layout)
    shapes = cell.shapes(layout.layer(pcells.LAYERS["metal1"]))
    # The supply bar at the top is wide. The other wire is the one to remove.
    wire = min(shapes.each(), key=lambda shape: shape.dbox.width())
    shapes.erase(wire)
    return layout


def rename_labels(names):
    """The inverter with other labels. A new name of None removes the label."""
    layout = new_layout()
    shapes = draw_inverter(layout).shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    for shape in list(shapes.each()):
        new = names.get(shape.text_string, shape.text_string)
        if new is None:
            shapes.erase(shape)
        else:
            shape.text_string = new
    return layout


def inverter_with_exchanged_labels():
    """The input has the label of the supply, and the supply has the label of the input."""
    return rename_labels({"in": "vdd", "vdd": "in"})


def inverter_without_a_label():
    return rename_labels({"out": None})


def logic_on_high_voltage():
    """A metal2 wire connects the drain of a logic HEMT to the drain of a power HEMT."""
    layout = new_layout()
    cell = layout.create_cell("logic_on_high_voltage")
    paint = pcells.Painter(cell)
    labels = cell.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    logic = {"wf": 18.0, "nf": 2, "l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
    power = {"wf": 20.0, "nf": 2, "l": 1.3, "lgs": 0.75, "lgd": 4.0, "wbar": 5.0}
    drains = []
    for device, sizes, x, names in (
        ("hemt_e", logic, 0.0, {"d": "d", "g": "g1", "s": "s1"}),
        ("hemt_p", power, 60.0, {"g": "g2", "s": "s2"}),
    ):
        variant = layout.create_cell(device, "FreeGAN", sizes)
        cell.insert(pya.DCellInstArray(variant, pya.DTrans(x, 0.0)))
        bars = pcells.metal_bars(**sizes, power=device == "hemt_p")
        bars = {terminal: bar.moved(x, 0.0) for terminal, bar in bars.items()}
        for terminal, name in names.items():
            center = bars[terminal].center()
            labels.insert(pya.DText(name, pya.DTrans(center.x, center.y)))
        d = bars["d"]
        paint.holes("via1", d.left + 0.5, d.bottom + 0.5, d.right - 0.5, d.top - 0.5)
        drains.append(d)
    left, right = drains
    paint.box("metal2", left.left, left.bottom, 50, left.top)
    paint.box("metal2", 48, left.bottom, 50, right.top)
    paint.box("metal2", 48, right.bottom, right.right, right.top)
    return layout


def metal2_drain():
    """A d-mode HEMT with four fingers. Its drain goes to metal2, and its label is there."""
    layout = new_layout()
    cell = layout.create_cell("metal2_drain")
    paint = pcells.Painter(cell)
    sizes = {"wf": 8.0, "nf": 4, "l": 2.0, "lgs": 2.0, "lgd": 3.0, "wbar": 2.0}
    cell.insert(pya.DCellInstArray(layout.create_cell("hemt_d", "FreeGAN", sizes), pya.DTrans()))
    bars = pcells.metal_bars(**sizes)
    drain = bars["d"]
    paint.box("metal2", drain.left, drain.bottom, drain.right, drain.top + 5)
    paint.holes("via1", drain.left + 0.5, drain.bottom + 0.5, drain.right - 0.5, drain.top - 0.5)
    for text, layer, x, y in (
        ("d", "metal2_label", drain.left + 1, drain.top + 4),
        ("g", "metal1_label", bars["g"].center().x, bars["g"].center().y),
        ("s", "metal1_label", bars["s"].center().x, bars["s"].center().y),
    ):
        cell.shapes(layout.layer(pcells.LAYERS[layer])).insert(pya.DText(text, pya.DTrans(x, y)))
    return layout


def four_metals(right=None):
    """Two HEMTs in series. All four metals connect them, and the labels are on metal3 and metal4.

    right is the end of the wire on metal4. If it is too short, the wire is open.
    """
    layout = new_layout()
    cell = layout.create_cell("four_metals")
    paint = pcells.Painter(cell)
    sizes = {"wf": 18.0, "nf": 1, "l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
    variant = layout.create_cell("hemt_e", "FreeGAN", sizes)
    bars = []
    for x in (0.0, 40.0):
        cell.insert(pya.DCellInstArray(variant, pya.DTrans(x, 0.0)))
        moved = {name: bar.moved(x, 0.0) for name, bar in pcells.metal_bars(**sizes).items()}
        bars.append(moved)

    def pile(box, top):
        """Stack vias on a metal1 bar, up to one metal."""
        for level in range(1, top):
            paint.holes(f"via{level}", box.left + 0.5, box.bottom + 0.5,
                        box.right - 0.5, box.top - 0.5)  # fmt: skip
            paint.box(f"metal{level + 1}", box.left, box.bottom, box.right, box.top)

    def label(text, layer, box):
        center = pya.DTrans(box.center().x, box.center().y)
        cell.shapes(layout.layer(pcells.LAYERS[layer])).insert(pya.DText(text, center))

    # The drain of the left transistor goes over the right one to its source.
    drain, source = bars[0]["d"], bars[1]["s"]
    pile(drain, 4)
    pile(source, 4)
    paint.box("metal4", drain.left, drain.bottom, 35, drain.top)
    paint.box("metal4", 33, source.bottom, 35, drain.top)
    paint.box("metal4", 33, source.bottom, right or source.right, source.top)
    pile(bars[1]["d"], 3)
    label("middle", "metal4_label", drain)
    label("d", "metal3_label", bars[1]["d"])
    for text, box in (("s", bars[0]["s"]), ("g1", bars[0]["g"]), ("g2", bars[1]["g"])):
        label(text, "metal1_label", box)
    return layout


def four_metals_with_open():
    return four_metals(right=38)


def power():
    """A power HEMT with four fingers. A logic HEMT without the marker has the same gate layer."""
    layout = new_layout()
    cell = layout.create_cell("power")
    sizes = {"wf": 20.0, "nf": 4, "l": 1.3, "lgs": 0.75, "lgd": 4.0, "wbar": 5.0}
    cell.insert(pya.DCellInstArray(layout.create_cell("hemt_p", "FreeGAN", sizes), pya.DTrans()))
    labels = cell.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    for text, box in pcells.metal_bars(**sizes, power=True).items():
        labels.insert(pya.DText(text, pya.DTrans(box.center().x, box.center().y)))
    return layout


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for function in (
        inverter_with_short, inverter_with_open, inverter_with_exchanged_labels,
        inverter_without_a_label, logic_on_high_voltage, metal2_drain, power,
        four_metals, four_metals_with_open,
    ):  # fmt: skip
        function().write(str(folder / f"{function.__name__}.gds"))
    (folder / "metal2_drain.cir").write_text(
        "* Four fingers with the drain on metal2\n"
        ".subckt metal2_drain d g s sub\n"
        "X1 d g s sub hemt_d w=32u l=2u lgs=2u lgd=3u nf=4\n"
        ".ends\n",
        encoding="utf-8",
    )
    (folder / "logic_on_high_voltage.cir").write_text(
        "* The connections are the same as in the layout, but they are not safe\n"
        ".subckt logic_on_high_voltage d g1 s1 g2 s2 sub\n"
        "X1 d g1 s1 sub hemt_e w=36u l=2u lgs=2u lgd=2u nf=2\n"
        "X2 d g2 s2 sub hemt_p w=40u l=1.3u lgs=0.75u lgd=4u nf=2\n"
        ".ends\n",
        encoding="utf-8",
    )
    (folder / "four_metals.cir").write_text(
        "* Two transistors in series\n"
        ".subckt four_metals d g1 g2 middle s sub\n"
        "X1 middle g1 s sub hemt_e w=18u l=2u lgs=2u lgd=2u nf=1\n"
        "X2 d g2 middle sub hemt_e w=18u l=2u lgs=2u lgd=2u nf=1\n"
        ".ends\n",
        encoding="utf-8",
    )
    for device in ("hemt_p", "hemt_e"):
        (folder / f"power_{device}.cir").write_text(
            "* Four fingers for 100 V\n"
            ".subckt power d g s sub\n"
            f"X1 d g s sub {device} w=80u l=1.3u lgs=0.75u lgd=4u nf=4\n"
            ".ends\n",
            encoding="utf-8",
        )


main(globals()["folder"])
