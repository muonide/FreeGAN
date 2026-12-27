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


def metal2_drain():
    """A d-mode HEMT with four fingers. Its drain goes to metal2, and its label is there."""
    layout = new_layout()
    cell = layout.create_cell("metal2_drain")
    paint = pcells.Painter(cell)
    sizes = {"wf": 8.0, "nf": 4, "l": 2.0, "lgs": 2.0, "lgd": 3.0, "wbar": 2.0}
    cell.insert(pya.DCellInstArray(layout.create_cell("hemt_d", "FreeGaN", sizes), pya.DTrans()))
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


def power():
    """A power HEMT with four fingers. A logic HEMT without the marker has the same gate layer."""
    layout = new_layout()
    cell = layout.create_cell("power")
    sizes = {"wf": 20.0, "nf": 4, "l": 1.3, "lgs": 0.75, "lgd": 4.0, "wbar": 5.0}
    cell.insert(pya.DCellInstArray(layout.create_cell("hemt_p", "FreeGaN", sizes), pya.DTrans()))
    labels = cell.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    for text, box in pcells.metal_bars(**sizes, power=True).items():
        labels.insert(pya.DText(text, pya.DTrans(box.center().x, box.center().y)))
    return layout


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for function in (inverter_with_short, inverter_with_open, metal2_drain, power):
        function().write(str(folder / f"{function.__name__}.gds"))
    (folder / "metal2_drain.cir").write_text(
        "* Four fingers with the drain on metal2\n"
        ".subckt metal2_drain d g s sub\n"
        "X1 d g s sub hemt_d w=32u l=2u lgs=2u lgd=3u nf=4\n"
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
