"""Draw the test layouts for the DRC deck. KLayout runs this script, see run_layout_tests.py.

    klayout -b -r tests/layout/make_drc_cases.py -rd folder=/tmp/drc

Each function with @breaks draws one layout with a deliberate error, and names every rule that
the deck must report for it. The functions with @breaks() draw correct layouts.
"""

import json
import sys
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcells"))
import freegan_pcells as pcells  # noqa: E402

CASES = []


def breaks(*rules):
    """Register a function as a test case, with the rules that it breaks."""

    def register(function):
        CASES.append((function, sorted(rules)))
        return function

    return register


def transistor(
    paint, gate=(4, 6), gate_end=11, source_end=2, drain_start=8, active_end=10,
    width=10, past_active=0.3, marks=("drain",), layer="gate_e",
):  # fmt: skip
    """Draw a transistor without contacts. The default values break no rule."""
    paint.box("active", 0, 0, active_end, width)
    paint.box("ohmic", -past_active, -past_active, source_end, width + past_active)
    paint.box("ohmic", drain_start, -past_active, active_end + past_active, width + past_active)
    paint.box(layer, gate[0], -1.1, gate[1], gate_end - 10 + width)
    if "source" in marks:
        paint.box("drain_mark", 0, 0, source_end, width)
    if "drain" in marks:
        paint.box("drain_mark", drain_start, 0, active_end, width)


def stack(paint, below, x=20.0, size=0.5, margin_below=0.5, margin_metal=0.5):
    """Draw one contact with its lower left corner at (x, 0), on the layer below."""
    if below:
        paint.box(below, x - margin_below, -0.5, x + size + 0.5, size + 0.5)
    paint.box("contact", x, 0, x + size, size)
    paint.box("metal1", x - margin_metal, -0.5, x + size + 0.5, size + 0.5)


def via(paint, size=0.5, margin1=0.5, margin2=0.5, level=1):
    """Draw one via from metal<level> to the metal above it."""
    paint.box(f"metal{level}", -margin1, -0.5, size + 0.5, size + 0.5)
    paint.box(f"via{level}", 0, 0, size, size)
    paint.box(f"metal{level + 1}", -margin2, -0.5, size + 0.5, size + 0.5)


# --- Correct layouts


@breaks()
def clean_transistors(paint):
    transistor(paint)


@breaks()
def clean_d_mode(paint):
    transistor(paint, layer="gate_d")


@breaks()
def clean_contacts_and_via(paint):
    stack(paint, "ohmic", x=0)
    stack(paint, "gate_e", x=10)
    stack(paint, "gate_d", x=20)


@breaks()
def clean_via(paint):
    via(paint)


@breaks()
def clean_stacked_vias(paint):
    for level in (1, 2, 3):
        via(paint, level=level)


# --- Layers and grid


@breaks("LM.1")
def reserved_layer(paint):
    paint.cell.shapes(paint.cell.layout().layer(61, 0)).insert(pya.Box(0, 0, 5000, 5000))


@breaks("LM.1")
def unknown_layer(paint):
    paint.cell.shapes(paint.cell.layout().layer(200, 0)).insert(pya.Box(0, 0, 5000, 5000))


@breaks("GR.1")
def off_grid(paint):
    paint.box("metal1", 0, 0, 5.02, 5)


@breaks("GR.2")
def odd_angle(paint):
    points = [(0, 0), (0, 4), (1, 6), (9, 6), (10, 4), (10, 0)]
    layer = paint.cell.layout().layer(pcells.LAYERS["metal1"])
    paint.cell.shapes(layer).insert(pya.DPolygon([pya.DPoint(x, y) for x, y in points]))


# --- Active area


@breaks("AA.1")
def narrow_active(paint):
    paint.box("active", 0, 0, 1.95, 10)


@breaks("AA.2")
def close_active(paint):
    paint.box("active", 0, 0, 5, 5)
    paint.box("active", 6.95, 0, 12, 5)


# --- Gates


@breaks("GE.1")
def narrow_gate_e(paint):
    paint.box("gate_e", 0, 0, 0.45, 5)


@breaks("GE.2")
def close_gate_e(paint):
    paint.box("gate_e", 0, 0, 2, 5)
    paint.box("gate_e", 2.45, 0, 4, 5)


@breaks("GE.3")
def short_gate_e(paint):
    transistor(paint, gate_end=10.45)


@breaks("GE.3")
def gate_e_flush_with_active(paint):
    transistor(paint, gate_end=10)


@breaks("GE.3", "HM.1")
def gate_e_stops_on_active(paint):
    transistor(paint, gate_end=9)


@breaks("GE.4")
def gate_e_near_active(paint):
    paint.box("active", 0, 0, 5, 5)
    paint.box("gate_e", 5.25, 0, 7, 5)


@breaks("GD.1")
def narrow_gate_d(paint):
    paint.box("gate_d", 0, 0, 0.45, 5)


@breaks("GD.2")
def close_gate_d(paint):
    paint.box("gate_d", 0, 0, 2, 5)
    paint.box("gate_d", 2.45, 0, 4, 5)


@breaks("GD.3")
def short_gate_d(paint):
    transistor(paint, gate_end=10.45, layer="gate_d")


@breaks("GD.4")
def gate_d_near_active(paint):
    paint.box("active", 0, 0, 5, 5)
    paint.box("gate_d", 5.25, 0, 7, 5)


@breaks("GG.1")
def close_gate_layers(paint):
    paint.box("gate_e", 0, 0, 2, 5)
    paint.box("gate_d", 2.45, 0, 4, 5)


@breaks("GG.1")
def crossing_gate_layers(paint):
    paint.box("gate_e", 0, 0, 2, 10)
    paint.box("gate_d", -4, 4, 6, 6)


# --- Ohmic metal


@breaks("OH.1")
def short_ohmic(paint):
    transistor(paint, active_end=9.95)


@breaks("OH.2")
def close_ohmic(paint):
    paint.box("ohmic", 0, 0, 3, 5)
    paint.box("ohmic", 3.95, 0, 7, 5)


@breaks("OH.3")
def ohmic_ends_too_early(paint):
    transistor(paint, past_active=0.25)


# --- Transistors


@breaks("GO.1", "FIT.2")
def gate_near_source(paint):
    transistor(paint, source_end=3.05)


@breaks("GO.1", "FIT.2")
def gate_very_near_drain(paint):
    transistor(paint, drain_start=6.95)


@breaks("GO.2", "FIT.2")
def gate_near_drain(paint):
    transistor(paint, drain_start=7.45)


@breaks("HM.1")
def gate_at_the_end_of_active(paint):
    paint.box("active", 0, 0, 10, 10)
    paint.box("ohmic", -0.3, -0.3, 2, 10.3)
    paint.box("gate_e", 4, -1, 12, 11)


@breaks("HM.2")
def no_drain(paint):
    transistor(paint, marks=())


@breaks("HM.2")
def two_drains(paint):
    transistor(paint, marks=("source", "drain"))


@breaks("HM.3")
def small_drain_marker(paint):
    transistor(paint, marks=())
    paint.box("drain_mark", 8, 0, 9.5, 10)


@breaks("HM.4", "FIT.2")
def no_source_contact(paint):
    transistor(paint)
    layout = paint.cell.layout()
    shapes = paint.cell.shapes(layout.layer(pcells.LAYERS["ohmic"]))
    for shape in list(shapes.each()):
        if shape.dbox.left < 0:
            shapes.erase(shape)


# --- Power transistors


def power_transistor(paint, gate=(2.75, 4.05), drain_start=8.05, active_end=10.05, **options):
    """Draw a power transistor without contacts. The default values break no rule."""
    transistor(paint, gate=gate, drain_start=drain_start, active_end=active_end, **options)
    paint.box("voltage_class", -0.3, -1.1, active_end + 0.3, 11)


def drain_wire(paint):
    """Connect the drain of a power transistor to a metal1 shape."""
    paint.box("contact", 8.8, 5, 9.3, 5.5)
    paint.box("metal1", 8.05, 4, 10.05, 6)


@breaks()
def clean_power_transistor(paint):
    power_transistor(paint)
    drain_wire(paint)
    paint.box("metal1", 14.05, 4, 16, 6)
    paint.box("active", 23.55, 0, 26, 5)


@breaks("HV.1", "FIT.5")
def power_gate_near_source(paint):
    power_transistor(paint, source_end=2.05)


@breaks("HV.2", "FIT.6")
def power_gate_near_drain(paint):
    power_transistor(paint, drain_start=8, active_end=10)


@breaks("HV.3")
def small_voltage_marker(paint):
    transistor(paint, gate=(2.75, 4.05), drain_start=8.05, active_end=10.05)
    paint.box("voltage_class", 0, 0, 10.05, 9)


@breaks("HV.4")
def power_gate_d(paint):
    power_transistor(paint, layer="gate_d")


@breaks("HV.5")
def active_near_power(paint):
    power_transistor(paint)
    paint.box("active", 23.5, 0, 26, 5)


@breaks("HV.6")
def metal1_near_power_drain(paint):
    power_transistor(paint)
    drain_wire(paint)
    paint.box("metal1", 14, 4, 16, 6)


@breaks("HV.6")
def metal2_near_power_drain(paint):
    power_transistor(paint)
    drain_wire(paint)
    paint.box("via1", 8.8, 5, 9.3, 5.5)
    paint.box("metal2", 8.05, 4, 10.05, 6)
    paint.box("metal2", 14, 4, 16, 6)


@breaks("HV.6")
def metal4_near_power_drain(paint):
    power_transistor(paint)
    drain_wire(paint)
    for level in (1, 2, 3):
        paint.box(f"via{level}", 8.8, 5, 9.3, 5.5)
        paint.box(f"metal{level + 1}", 8.05, 4, 10.05, 6)
    paint.box("metal4", 14, 4, 16, 6)


@breaks("HV.6")
def drain_metal_over_power_gate(paint):
    power_transistor(paint)
    drain_wire(paint)
    paint.box("metal1", 2, 4, 9, 6)


# --- Contacts


@breaks("CO.1")
def large_contact(paint):
    stack(paint, "ohmic", size=0.55)


@breaks("CO.1")
def small_contact(paint):
    stack(paint, "ohmic", size=0.45)


@breaks("CO.2")
def close_contacts(paint):
    stack(paint, "ohmic", x=0)
    stack(paint, "ohmic", x=0.95)


@breaks("CO.3")
def contact_near_ohmic_edge(paint):
    stack(paint, "ohmic", margin_below=0.25)


@breaks("CO.4")
def contact_near_gate_e_edge(paint):
    stack(paint, "gate_e", margin_below=0.25)


@breaks("CO.4")
def contact_near_gate_d_edge(paint):
    stack(paint, "gate_d", margin_below=0.25)


@breaks("CO.5")
def contact_on_nothing(paint):
    stack(paint, None)


@breaks("CO.6")
def gate_contact_near_active(paint):
    transistor(paint)
    paint.box("contact", 4.75, -0.75, 5.25, -0.25)
    paint.box("metal1", 4, -1.1, 6, 0.1)


@breaks("CO.6")
def gate_contact_on_active(paint):
    transistor(paint)
    paint.box("contact", 4.75, 5, 5.25, 5.5)
    paint.box("metal1", 4, 4, 6, 6)


# --- Resistor, capacitor, and bond pad


def resistor(paint, mark_right=12.3, length=8, width=5):
    """Draw a resistor without contacts. The default values break no rule."""
    right = length + 4
    paint.box("active", 0, 0, right, width)
    paint.box("resistor_mark", -0.3, -0.3, mark_right, width + 0.3)
    paint.box("ohmic", -0.3, -0.3, 2, width + 0.3)
    paint.box("ohmic", right - 2, -0.3, right + 0.3, width + 0.3)


def capacitor(paint, size=10, enclosure=0.5, via_margin=0.5):
    """Draw a capacitor with one via. The default values break no rule."""
    paint.box("metal1", -enclosure, -2, size + 4, size + 2)
    paint.box("mim_top", 0, 0, size, size)
    paint.box("via1", via_margin, 2, via_margin + 0.5, 2.5)
    paint.box("metal2", -0.5, 0, size, size)


def pad(paint, x=0, size=80, enclosure=5):
    paint.box("metal2", x - enclosure, -5, x + size + 5, 85)
    paint.box("pad_opening", x, 0, x + size, 80)


@breaks()
def clean_resistor(paint):
    resistor(paint)


@breaks()
def clean_capacitor(paint):
    capacitor(paint)
    paint.box("via1", 10.5, 2, 11, 2.5)
    paint.box("metal2", 10.5 - 0.5, 1.5, 11.5, 3)


@breaks()
def clean_pads(paint):
    pad(paint)
    pad(paint, x=120)
    paint.box("active", 0, 90, 5, 95)


@breaks("RS.1")
def small_resistor_marker(paint):
    resistor(paint, mark_right=10)


@breaks("RS.2", "HM.2")
def gate_on_resistor(paint):
    resistor(paint, mark_right=10.3, length=6, width=10)
    paint.box("gate_e", 4, -1, 6, 11)


@breaks("RS.3")
def resistor_with_one_contact(paint):
    paint.box("active", 0, 0, 12, 5)
    paint.box("resistor_mark", 0, 0, 12, 5)
    paint.box("ohmic", -0.3, -0.3, 2, 5.3)


@breaks("RS.3")
def bent_resistor(paint):
    resistor(paint)
    paint.box("active", 5, 0, 8, 9)
    paint.box("resistor_mark", 5, 0, 8, 9)


@breaks("MI.1")
def small_capacitor(paint):
    capacitor(paint, size=4.95)


@breaks("MI.2")
def close_capacitors(paint):
    capacitor(paint)
    paint.box("metal1", 0, 0, 30, 10)
    paint.box("mim_top", 10.95, 0, 20, 10)


@breaks("MI.3")
def capacitor_near_metal1_edge(paint):
    capacitor(paint, enclosure=0.45)


@breaks("MI.4")
def via_near_capacitor_edge(paint):
    capacitor(paint, via_margin=0.45)


@breaks("MI.5")
def bottom_via_near_capacitor(paint):
    capacitor(paint)
    paint.box("via1", 10.45, 2, 10.95, 2.5)
    paint.box("metal2", 10, 1.5, 11.5, 3)


@breaks("MI.6")
def bent_capacitor(paint):
    capacitor(paint)
    paint.box("metal1", 0, 0, 7, 20)
    paint.box("mim_top", 0, 0, 6, 16)


@breaks("PD.1")
def small_pad(paint):
    pad(paint, size=79.95)


@breaks("PD.2")
def pad_near_metal2_edge(paint):
    pad(paint, enclosure=4.95)


@breaks()
def clean_pad_of_four_metals(paint):
    pcells.draw_pad(paint.cell, 80, metals=4)


@breaks("PD.2")
def pad_on_metal2_of_four_metals(paint):
    pad(paint)
    paint.box("metal3", 200, 0, 205, 5)


@breaks("PD.3")
def close_pads(paint):
    pad(paint)
    pad(paint, x=119.95)


@breaks("PD.4")
def pad_near_active(paint):
    pad(paint)
    paint.box("active", 0, 89.95, 5, 95)


@breaks("PD.4")
def pad_on_active(paint):
    pad(paint)
    paint.box("active", 20, 20, 25, 25)


# --- Metal and via


@breaks("M1.1")
def narrow_metal1(paint):
    paint.box("metal1", 0, 0, 0.45, 5)


@breaks("M1.2")
def close_metal1(paint):
    paint.box("metal1", 0, 0, 2, 5)
    paint.box("metal1", 2.45, 0, 4, 5)


@breaks("M1.3")
def contact_near_metal1_edge(paint):
    stack(paint, "ohmic", margin_metal=0.25)


@breaks("M1.3")
def contact_without_metal1(paint):
    paint.box("ohmic", 0, 0, 3, 3)
    paint.box("contact", 1, 1, 1.5, 1.5)


@breaks("V1.1")
def large_via(paint):
    via(paint, size=0.55)


@breaks("V1.2")
def close_vias(paint):
    via(paint)
    paint.box("via1", 0.95, 0, 1.45, 0.5)
    paint.box("metal1", 0, -0.5, 2, 1)
    paint.box("metal2", 0, -0.5, 2, 1)


@breaks("V1.3")
def via_near_metal1_edge(paint):
    via(paint, margin1=0.25)


@breaks("M2.1")
def narrow_metal2(paint):
    paint.box("metal2", 0, 0, 0.45, 5)


@breaks("M2.2")
def close_metal2(paint):
    paint.box("metal2", 0, 0, 2, 5)
    paint.box("metal2", 2.45, 0, 4, 5)


@breaks("M2.3")
def via_near_metal2_edge(paint):
    via(paint, margin2=0.25)


def upper_metal(level, width, space):
    """Register one error layout for each rule of a via and of the metal above it."""
    hole, metal = f"V{level}", f"M{level + 1}"
    name = f"metal{level + 1}"

    def two_boxes(paint, right, left):
        paint.box(name, 0, 0, right, 5)
        paint.box(name, left, 0, left + 3, 5)

    def close_holes(paint):
        via(paint, level=level)
        paint.box(f"via{level}", 0.95, 0, 1.45, 0.5)
        for number in (level, level + 1):
            paint.box(f"metal{number}", 0, -0.5, 2, 1)

    layouts = {
        f"narrow_{name}": (f"{metal}.1", lambda p: two_boxes(p, width - 0.05, 10)),
        f"close_{name}": (f"{metal}.2", lambda p: two_boxes(p, 2, 1.95 + space)),
        f"via{level}_near_{name}_edge": (
            f"{metal}.3",
            lambda p: via(p, margin2=0.25, level=level),
        ),
        f"large_via{level}": (f"{hole}.1", lambda p: via(p, size=0.55, level=level)),
        f"close_via{level}": (f"{hole}.2", close_holes),
        f"via{level}_near_metal{level}_edge": (
            f"{hole}.3",
            lambda p: via(p, margin1=0.25, level=level),
        ),
        f"via{level}_without_{name}": (
            f"{metal}.3",
            lambda p: (p.box(f"metal{level}", 0, 0, 3, 3), p.box(f"via{level}", 1, 1, 1.5, 1.5)),
        ),
    }
    for title, (rule, function) in layouts.items():
        function.__name__ = title
        breaks(rule)(function)


upper_metal(2, width=0.5, space=0.5)
upper_metal(3, width=1.0, space=1.0)


# --- Range of the model fit


@breaks("FIT.1")
def short_channel(paint):
    transistor(paint, gate=(4, 5.5), drain_start=7.5)


@breaks("FIT.2")
def long_drain_spacing(paint):
    transistor(paint, drain_start=8.5, active_end=11)


@breaks("FIT.3")
def narrow_finger(paint):
    transistor(paint, width=5.95)


@breaks("FIT.4")
def short_power_channel(paint):
    power_transistor(paint, gate=(2.75, 4), drain_start=8, active_end=10)


@breaks("FIT.5")
def long_power_source_spacing(paint):
    power_transistor(paint, gate=(2.8, 4.1), drain_start=8.1, active_end=10.1)


@breaks("FIT.6")
def long_power_drain_spacing(paint):
    power_transistor(paint, drain_start=8.1, active_end=10.1)


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    expected = {}
    for function, rules in CASES:
        layout = pya.Layout()
        layout.dbu = pcells.DBU
        painter = pcells.Painter(layout.create_cell(function.__name__))
        function(painter)
        layout.write(str(folder / f"{function.__name__}.gds"))
        expected[function.__name__] = rules
    (folder / "expected.json").write_text(json.dumps(expected, indent=2), encoding="utf-8")


main(globals()["folder"])
