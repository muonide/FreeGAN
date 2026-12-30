"""KLayout Pcells of FreeGAN: the HEMTs, a 2DEG resistor, a MIM capacitor, and a bond pad.

hemt_e and hemt_d are for logic, and hemt_p is for 100 V.

Open them in the KLayout window:

    klayout -e -l tech/freegan.lyp -rm pcells/freegan_pcells.py

Then use Edit > Instance, and choose the library "FreeGAN".

The layout of a transistor with two fingers, seen from above:

    ============ drain bar (metal1)
        |  D  |
     S  |     |  S      The fingers of the gate run from bottom to top.
        |     |
    ============ source bar (metal1)
      ========   gate bar (gate layer and metal1)

The fingers cross under the source bar, not under the drain bar. This keeps the
capacitance between the gate and the drain small.
"""

import csv
import re
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[1]
DBU = 0.001  # Micrometers for each database unit.


def read_rules():
    """Return {rule ID: value} from params/design_rules.yaml.

    The Python in KLayout has no YAML package, so this reads only the names and the values.
    """
    text = (ROOT / "params" / "design_rules.yaml").read_text(encoding="utf-8")
    pairs = re.findall(r"^- name: drc\.(\S+)\n  value: (\S+)$", text, flags=re.MULTILINE)
    return {name.upper(): float(value) for name, value in pairs}


def read_layers():
    """Return {layer name: pya.LayerInfo} for the used layers of tech/layermap.csv."""
    with open(ROOT / "tech" / "layermap.csv", encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["status"] == "used"]
    return {
        row["name"]: pya.LayerInfo(int(row["gds"]), int(row["datatype"]), row["name"])
        for row in rows
    }


RULES = read_rules()
LAYERS = read_layers()

# The allowed range of each size, in micrometers. The lower limits are design rules.
# The upper limits keep the devices in the 15 V logic class. They are not physical limits.
LIMITS = {
    "wf": (RULES["AA.1"], 200.0),
    "l": (RULES["GE.1"], 10.0),
    "lgs": (RULES["GO.1"], 5.0),
    "lgd": (RULES["GO.2"], 10.0),
    "wbar": (RULES["M1.1"], 20.0),
}
MAX_FINGERS = 50
# The power HEMT. Longer fingers would lose too much voltage in metal1.
POWER_LIMITS = {
    "wf": (RULES["FIT.3"], 100.0),
    "l": (RULES["GE.1"], 3.0),
    "lgs": (RULES["HV.1"], 2.0),
    "lgd": (RULES["HV.2"], 10.0),
    "wbar": (RULES["M1.1"], 100.0),
}

# The distance from a contact to the edge of the layers above it and below it.
MARGIN = max(RULES["CO.3"], RULES["CO.4"], RULES["M1.3"])


def snap(value):
    """Round a size in micrometers to the layout grid."""
    grid = RULES["GR.1"]
    return round(round(value / grid) * grid, 6)


def outside_fit(wf, l, lgs, lgd, fit=("FIT.1", "FIT.2", "FIT.2")):  # noqa: E741
    """Return the names of the sizes for which the models are not fitted."""
    names = [
        name
        for name, value, rule in zip(("l", "lgs", "lgd"), (l, lgs, lgd), fit, strict=True)
        if abs(value - RULES[rule]) > 1e-6
    ]
    return names + (["wf"] if wf < RULES["FIT.3"] - 1e-6 else [])


class Painter:
    """Draw rectangles, in micrometers, into one cell."""

    def __init__(self, cell):
        self.cell = cell

    def box(self, layer, left, bottom, right, top):
        index = self.cell.layout().layer(LAYERS[layer])
        shape = pya.DBox(left, bottom, right, top).to_itype(self.cell.layout().dbu)
        self.cell.shapes(index).insert(shape)

    def holes(self, layer, left, bottom, right, top):
        """Fill a rectangle with as many contacts or vias as possible, and center them."""
        size, space = RULES["CO.1"], RULES["CO.2"]

        def positions(low, high):
            count = int((high - low + space) / (size + space) + 1e-6)
            used = count * size + (count - 1) * space
            first = snap(low + (high - low - used) / 2)
            return [first + i * (size + space) for i in range(count)]

        for x in positions(left, right):
            for y in positions(bottom, top):
                self.box(layer, x, y, x + size, y + size)


def metal_bars(wf, nf, l, lgs, lgd, wbar, power=False):  # noqa: E741
    """Return the metal1 bars of a HEMT as {"d": DBox, "g": DBox, "s": DBox}.

    wf is the width of one finger, nf is the number of fingers, and wbar is the width of the
    source bar and the drain bar. A power HEMT has more space around its
    drain metal. The lower left corner of the active area is at (0, 0).
    """
    gap = RULES["M1.2"]
    source_gap = RULES["HV.6"] if power else gap
    drain_gap = RULES["GE.3"] + RULES["HV.6"] if power else gap
    gate_to_drain = RULES["HV.2"] if power else RULES["GO.2"]
    gate_bar = RULES["CO.1"] + 2 * MARGIN
    total = (nf + 1) * RULES["OH.1"] + nf * (l + lgs + lgd)

    # The gate bar goes from the first gate to the last gate. If that is too short for one
    # contact, make it longer on both sides.
    left = RULES["OH.1"] + lgs
    last_spacing = lgd if nf % 2 == 1 else lgs
    right = total - RULES["OH.1"] - last_spacing
    missing = max(0.0, gate_bar - (right - left))
    left = snap(left - missing / 2)
    right = snap(max(right, left + gate_bar))

    # The gate bar must stay away from the source bar and from the end of the drain contacts.
    gate_top = min(-source_gap - wbar - gap, -RULES["OH.3"] - gate_to_drain)
    return {
        "s": pya.DBox(0, snap(-source_gap - wbar), snap(total), -source_gap),
        "d": pya.DBox(0, snap(wf + drain_gap), snap(total), snap(wf + drain_gap + wbar)),
        "g": pya.DBox(left, snap(gate_top - gate_bar), right, snap(gate_top)),
    }


def draw_hemt(cell, gate_layer, wf, nf, l, lgs, lgd, wbar, power=False):  # noqa: E741
    """Draw one HEMT. metal_bars explains the sizes."""
    paint = Painter(cell)
    bars = metal_bars(wf, nf, l, lgs, lgd, wbar, power)
    past_active = RULES["OH.3"]

    # Go from left to right: source, gate, drain, gate, source, and so on.
    left = 0.0
    for i in range(nf + 1):
        is_drain = i % 2 == 1
        right = snap(left + RULES["OH.1"])
        # The outer contacts also cover the end of the active area.
        ohmic_left = left - (past_active if i == 0 else 0)
        ohmic_right = right + (past_active if i == nf else 0)
        paint.box("ohmic", ohmic_left, -past_active, ohmic_right, wf + past_active)
        paint.holes("contact", left + MARGIN, MARGIN, right - MARGIN, wf - MARGIN)
        if is_drain:
            paint.box("drain_mark", left, 0, right, wf)
            paint.box("metal1", left, 0, right, bars["d"].top)
        else:
            paint.box("metal1", left, bars["s"].bottom, right, wf)
        if i < nf:
            before, after = (lgd, lgs) if is_drain else (lgs, lgd)
            gate_left = snap(right + before)
            gate_right = snap(gate_left + l)
            paint.box(gate_layer, gate_left, bars["g"].bottom, gate_right, wf + RULES["GE.3"])
            left = snap(gate_right + after)
    paint.box("active", 0, 0, right, wf)
    if power:
        paint.box(
            "voltage_class", -past_active, bars["g"].bottom, right + past_active, bars["d"].top
        )

    for bar in bars.values():
        paint.box("metal1", bar.left, bar.bottom, bar.right, bar.top)
    g = bars["g"]
    paint.box(gate_layer, g.left, g.bottom, g.right, g.top)
    paint.holes("contact", g.left + MARGIN, g.bottom + MARGIN, g.right - MARGIN, g.top - MARGIN)


class Hemt(pya.PCellDeclarationHelper):
    """A HEMT for 5 V logic. The subclasses set the name, the gate layer, and other limits."""

    device = ""
    gate_layer = ""
    limits = LIMITS
    fit = ("FIT.1", "FIT.2", "FIT.2")  # The rules with the fitted l, lgs, and lgd.
    fingers = {"wf": 18.0, "nf": 2, "wbar": 2.0}
    power = False

    def __init__(self):
        super().__init__()
        size = self.TypeDouble
        self.param("wf", size, "Width of one finger", unit="um", default=self.fingers["wf"])
        self.param("nf", self.TypeInt, "Number of fingers", default=self.fingers["nf"])
        self.param("l", size, "Gate length", unit="um", default=RULES[self.fit[0]])
        self.param("lgs", size, "Gate-to-source spacing", unit="um", default=RULES[self.fit[1]])
        self.param("lgd", size, "Gate-to-drain spacing", unit="um", default=RULES[self.fit[2]])
        self.param(
            "wbar",
            size,
            "Width of the source and drain bars",
            unit="um",
            default=self.fingers["wbar"],
        )

    def display_text_impl(self):
        outside = outside_fit(self.wf, self.l, self.lgs, self.lgd, self.fit)
        note = f" MODEL NOT FITTED FOR {', '.join(outside)}" if outside else ""
        return f"{self.device} w={self.wf * self.nf:g}u l={self.l:g}u nf={self.nf}{note}"

    def coerce_parameters_impl(self):
        """Move each size to the grid and into its allowed range."""
        for name, (low, high) in self.limits.items():
            setattr(self, name, snap(min(max(getattr(self, name), low), high)))
        self.nf = min(max(self.nf, 1), MAX_FINGERS)

    def produce_impl(self):
        draw_hemt(
            self.cell,
            self.gate_layer,
            self.wf,
            self.nf,
            self.l,
            self.lgs,
            self.lgd,
            self.wbar,
            self.power,
        )


class HemtE(Hemt):
    """The e-mode HEMT. p-GaN under the gate metal makes its threshold voltage positive."""

    device = "hemt_e"
    gate_layer = "gate_e"


class HemtD(Hemt):
    """The d-mode HEMT. Its gate metal lies directly on the AlGaN barrier."""

    device = "hemt_d"
    gate_layer = "gate_d"


class HemtP(Hemt):
    """The 100 V power HEMT: an e-mode HEMT with a longer drain side, and the voltage marker."""

    device = "hemt_p"
    gate_layer = "gate_e"
    limits = POWER_LIMITS
    fit = ("FIT.4", "FIT.5", "FIT.6")
    fingers = {"wf": 50.0, "nf": 20, "wbar": 20.0}
    power = True


# The range of the resistor, the capacitor, and the pad. The upper limits are a choice.
RESISTOR_LIMITS = {"w": (RULES["AA.1"], 100.0), "l": (2.0, 1000.0)}
CAPACITOR_LIMITS = {"w": (RULES["MI.1"], 200.0), "l": (RULES["MI.1"], 200.0)}
PAD_LIMITS = {"size": (RULES["PD.1"], 200.0)}


def resistor_bars(w, l):  # noqa: E741
    """Return the metal1 bars of a resistor as {"p": DBox, "n": DBox}. It is horizontal."""
    end = RULES["OH.1"]
    return {"p": pya.DBox(0, 0, end, w), "n": pya.DBox(end + l, 0, 2 * end + l, w)}


def draw_resistor(cell, w, l):  # noqa: E741
    """Draw a strip of 2DEG between two ohmic contacts."""
    paint = Painter(cell)
    past_active = RULES["OH.3"]
    right = snap(2 * RULES["OH.1"] + l)
    paint.box("active", 0, 0, right, w)
    paint.box("resistor_mark", -past_active, -past_active, right + past_active, w + past_active)
    for bar in resistor_bars(w, l).values():
        outer_left = bar.left - (past_active if bar.left == 0 else 0)
        outer_right = bar.right + (past_active if bar.left > 0 else 0)
        paint.box("ohmic", outer_left, -past_active, outer_right, w + past_active)
        paint.box("metal1", bar.left, bar.bottom, bar.right, bar.top)
        paint.holes("contact", bar.left + MARGIN, MARGIN, bar.right - MARGIN, w - MARGIN)


def capacitor_bars(w, l):  # noqa: E741
    """Return the terminals of a capacitor: "p" is on metal2, and "n" is on metal1, at the right."""
    edge = 2 * RULES["MI.3"]
    return {"p": pya.DBox(0, 0, w, l), "n": pya.DBox(w + edge, -edge, w + edge + 2, l + edge)}


def draw_capacitor(cell, w, l):  # noqa: E741
    """Draw the top plate, the metal2 above it, and the larger metal1 plate below it."""
    paint = Painter(cell)
    bars = capacitor_bars(w, l)
    edge, inside = 2 * RULES["MI.3"], RULES["MI.4"]
    paint.box("metal1", -edge, -edge, bars["n"].right, l + edge)
    paint.box("mim_top", 0, 0, w, l)
    paint.box("metal2", 0, 0, w, l)
    paint.holes("via1", inside, inside, w - inside, l - inside)


def draw_pad(cell, size, metals=2):
    """Draw a bond pad. Its lower left corner is at (0, 0), and it is larger than the opening.

    metals is the number of metals of the chip: 2 or 4.
    """
    paint = Painter(cell)
    edge = RULES["PD.2"]
    outside = snap(size + 2 * edge)
    for i in range(1, metals + 1):
        paint.box(f"metal{i}", 0, 0, outside, outside)
    paint.box("pad_opening", edge, edge, edge + size, edge + size)
    # The vias are beside the opening, so that they are not under the bond.
    for i in range(1, metals):
        paint.holes(f"via{i}", 1, edge, edge - 1, edge + size)
        paint.holes(f"via{i}", edge + size + 1, edge, outside - 1, edge + size)


class Passive(pya.PCellDeclarationHelper):
    """A Pcell with sizes in micrometers. The subclasses set the rest."""

    device = ""
    limits = {}
    sizes = {}  # {name: (text, default)}
    draw = None

    def __init__(self):
        super().__init__()
        for name, (text, default) in self.sizes.items():
            self.param(name, self.TypeDouble, text, unit="um", default=default)

    def display_text_impl(self):
        sizes = " ".join(f"{name}={getattr(self, name):g}u" for name in self.sizes)
        return f"{self.device} {sizes}"

    def coerce_parameters_impl(self):
        for name, (low, high) in self.limits.items():
            setattr(self, name, snap(min(max(getattr(self, name), low), high)))

    def produce_impl(self):
        type(self).draw(self.cell, *(getattr(self, name) for name in self.sizes))


class Res2deg(Passive):
    """A resistor from the 2DEG."""

    device = "res_2deg"
    limits = RESISTOR_LIMITS
    sizes = {"w": ("Width", 5.0), "l": ("Length between the contacts", 50.0)}
    draw = staticmethod(draw_resistor)


class CapMim(Passive):
    """A capacitor between metal1 and a plate below metal2."""

    device = "cap_mim"
    limits = CAPACITOR_LIMITS
    sizes = {"w": ("Width of the top plate", 20.0), "l": ("Height of the top plate", 20.0)}
    draw = staticmethod(draw_capacitor)


class Pad(Passive):
    """A bond pad on all metals of the chip. It is not a device, so LVS sees only its metal."""

    device = "pad"
    limits = PAD_LIMITS
    sizes = {"size": ("Width of the opening", RULES["PD.1"])}
    draw = staticmethod(draw_pad)

    def __init__(self):
        super().__init__()
        self.param("four", self.TypeBoolean, "The chip has four metals", default=False)

    def produce_impl(self):
        draw_pad(self.cell, self.size, 4 if self.four else 2)


class FreeGAN(pya.Library):
    """The KLayout library with all Pcells."""

    def __init__(self):
        super().__init__()
        self.description = "FreeGAN devices"
        for declaration in (HemtE, HemtD, HemtP, Res2deg, CapMim, Pad):
            self.layout().register_pcell(declaration.device, declaration())
        self.register("FreeGAN")


FreeGAN()
