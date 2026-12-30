#!/usr/bin/env python3
"""Draw the layer stack and a top view of a HEMT, and write the layer tables of the main README.

The names, GDS numbers, colors, and purposes come from tech/layermap.csv. The thicknesses come from
metal_stack.yaml, logic_hemt.yaml, and passives.yaml in params/. Change a value there, and then run
this script.
"""

import argparse
import csv
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
README = REPO / "README.md"
START, END = "<!-- layer tables: start -->", "<!-- layer tables: end -->"

# The status that draw_stack() expects. The reserved layers are above the line in the drawing.
DRAWN = {
    "used": (
        *("active", "gate_e", "gate_d", "ohmic", "contact"),
        *("metal1", "via1", "metal2", "via2", "metal3", "via3", "metal4"),
    ),
    "reserved": ("via_rdl", "rdl"),
}

THEMES = {
    "light": {
        "text": "#1f2328", "muted": "#59636e", "oxide": "#e4edf5", "p-GaN": "#f6b9b9",
        "AlGaN": "#f3c98b", "GaN": "#b9dcc0", "AlN": "#cfc4e6", "silicon": "#c9ced6",
        "2DEG": "#0550ae",
    },
    "dark": {
        "text": "#f0f6fc", "muted": "#9da7b3", "oxide": "#26313f", "p-GaN": "#8f3b3b",
        "AlGaN": "#8a5f1e", "GaN": "#275d3a", "AlN": "#5a4a85", "silicon": "#4a515c",
        "2DEG": "#79c0ff",
    },
}  # fmt: skip


def read_layers():
    """Return {layer name: row} from the layer map."""
    with open(REPO / "tech" / "layermap.csv", encoding="utf-8", newline="") as file:
        return {row["name"]: row for row in csv.DictReader(file)}


def read_yaml(path):
    return yaml.safe_load((REPO / path).read_text(encoding="utf-8"))


# --- The drawing


class Drawing:
    """Collect the shapes of one SVG file. Lengths are in pixels, and y goes down."""

    def __init__(self, theme, layers):
        self.theme = theme
        self.layers = layers
        self.shapes = []

    def film(self, name, left, top, right, bottom):
        """Draw a material that has no layer in the layout."""
        self.box(left, top, right, bottom, f'fill="{self.theme[name]}"')

    def layer(self, name, left, top, right, bottom):
        """Draw a layer of the layout. A reserved layer gets only a dashed outline."""
        row = self.layers[name]
        style = f'fill="{row["color"]}" stroke="{self.theme["text"]}" stroke-width="1.5"'
        if row["status"] == "reserved":
            style = f'fill="none" stroke="{self.theme["muted"]}" stroke-width="2.5"'
            style += ' stroke-dasharray="7 5"'
        self.box(left, top, right, bottom, style)

    def box(self, left, top, right, bottom, style):
        size = f'width="{right - left}" height="{bottom - top}"'
        self.shapes.append(f'<rect x="{left}" y="{top}" {size} {style}/>')

    def line(self, x1, y1, x2, y2, color="muted", style='stroke-width="1.5"'):
        ends = f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"'
        self.shapes.append(f'<line {ends} stroke="{self.theme[color]}" {style}/>')

    def text(self, x, y, text, color="text", size=24, anchor="start", weight="normal"):
        fill = self.theme.get(color, color)
        style = f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}"'
        self.shapes.append(f'<text x="{x}" y="{y}" {style}>{text}</text>')

    def label(self, name, x, y, label_y=None):
        """Write a name on the right side, with a line to the point (x, y)."""
        label_y = label_y or y
        self.line(x, y, 526, label_y)
        self.text(534, label_y + 8, name)


# The top view: the Pcell hemt_e with one finger of 12 µm, in micrometers. If draw_hemt() in
# pcells/freegan_pcells.py changes, change these shapes too. y goes up.
TOP_VIEW = {
    "active": [[(0, 0), (10, 0), (10, 12), (0, 12)]],
    "ohmic": [
        [(-0.3, -0.3), (2, -0.3), (2, 12.3), (-0.3, 12.3)],
        [(8, -0.3), (10.3, -0.3), (10.3, 12.3), (8, 12.3)],
    ],
    "gate_e": [[(4, -4.1), (6, -4.1), (6, 12.5), (4, 12.5)]],
    "metal1": [
        [(0, -2.5), (10, -2.5), (10, -0.5), (2, -0.5), (2, 12), (0, 12)],
        [(8, 0), (10, 0), (10, 14.5), (0, 14.5), (0, 12.5), (8, 12.5)],
        [(4, -4.1), (6, -4.1), (6, -3), (4, -3)],
    ],
    "contact": [
        [(x, y), (x + 0.5, y), (x + 0.5, y + 0.5), (x, y + 0.5)]
        for x, y in [(4.75, -3.8), *((x, i + 0.75) for x in (0.75, 8.75) for i in range(11))]
    ],
}


def draw_top_view(theme, layers):
    """Return the SVG text of an e-mode HEMT from above, with the contact of its gate."""
    d = Drawing(theme, layers)
    scale = 36

    def place(x, y):
        return round(24 + scale * x, 1), round(474 - scale * y, 1)

    for name, polygons in TOP_VIEW.items():
        style = f'fill="{layers[name]["color"]}"'
        if name == "metal1":  # The layers under the metal stay visible.
            style += f' fill-opacity="0.45" stroke="{theme["text"]}" stroke-width="1.5"'
        for points in polygons:
            corners = " ".join(f"{x},{y}" for x, y in (place(*point) for point in points))
            d.shapes.append(f'<polygon points="{corners}" {style}/>')

    for name, x, y in (("drain", 2, 13.5), ("source", 2, -1.5)):
        x, y = place(x, y)
        d.text(x, y + 8, name, anchor="middle", weight="bold")
    x, y = place(5, -3.55)
    ring = f'fill="none" stroke="{theme["text"]}" stroke-width="3"'
    d.shapes.append(f'<circle cx="{x}" cy="{y}" r="30" {ring}/>')
    d.line(x + 30, y, 424, y, "text", 'stroke-width="2"')
    d.text(432, y + 8, "gate contact", weight="bold")

    left, y = place(-0.6, 6)
    d.line(left, y, 424, y, "text", 'stroke-width="3" stroke-dasharray="12 7"')
    d.text(432, y + 8, "cross-section")
    for name, x, y in (
        ("metal1", 10, 13.5), ("ohmic", 10.15, 11), ("active", 7, 8.5), ("gate_e", 5, 3.5),
        ("metal1", 10, -1.5),
    ):  # fmt: skip
        x, y = place(x, y)
        d.line(x, y, 424, y, "text")
        d.text(432, y + 8, name)
    middle = place(5, 0)[0]
    d.text(middle, 722, "E-mode HEMT from above", anchor="middle", weight="bold")
    d.text(middle, 750, "D-mode: the same, with gate_d", "muted", 22, "middle")
    return svg("A HEMT from above, with the contact at the end of its gate", 590, d.shapes)


def svg(title, width, shapes):
    """Return an SVG file. Both drawings have the same height, so that they fit side by side."""
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -84 {width} 848" role="img"'
        ' font-family="Helvetica, Arial, sans-serif">',
        f"<title>{title}</title>",
        *shapes,
        "</svg>",
        "",
    ])  # fmt: skip


def draw_stack(theme, layers):
    """Return the SVG text of a section through an e-mode HEMT and a d-mode HEMT."""
    d = Drawing(theme, layers)

    for status, names in DRAWN.items():
        for name in names:
            if layers[name]["status"] != status:
                raise SystemExit(f"The status of {name} changed. Move it in draw_stack().")

    # The upper metals are above the line, and the usable layers are below it.
    d.layer("rdl", 155, -70, 355, -22)
    d.film("oxide", 10, 86, 500, 540)
    d.layer("via_rdl", 240, -22, 270, 104)
    d.layer("metal4", 130, 104, 380, 152)
    d.layer("via3", 240, 152, 270, 186)
    d.layer("metal3", 130, 186, 380, 220)
    d.layer("via2", 240, 220, 270, 288)
    d.text(10, -40, "Planned", weight="bold")
    d.line(10, 36, 710, 36, style='stroke-width="2"')
    d.text(10, 70, "Usable today", weight="bold")

    # The wafer. The etch removes the AlGaN and some GaN between the two transistors.
    d.film("GaN", 10, 540, 500, 600)
    d.film("AlN", 10, 600, 500, 624)
    d.film("silicon", 10, 624, 500, 690)

    transistors = ((10, "gate_e", "E-mode HEMT", "off"), (274, "gate_d", "D-mode HEMT", "on"))
    for left, gate, title, state in transistors:
        right = left + 226
        d.film("GaN", left, 514, right, 540)
        d.film("AlGaN", left, 490, right, 514)
        dash = 'stroke-width="5" stroke-dasharray="9 5"'
        middle = left + 113
        if gate == "gate_e":  # At 0 V, there are no electrons under the e-mode gate.
            d.line(left, 518, middle - 38, 518, "2DEG", dash)
            d.line(middle + 38, 518, right, 518, "2DEG", dash)
            d.film("p-GaN", middle - 38, 462, middle + 38, 490)
            d.text(middle, 483, "p-GaN", size=21, anchor="middle")
        else:
            d.line(left, 518, right, 518, "2DEG", dash)
        bottom = 462 if gate == "gate_e" else 490
        d.layer(gate, middle - 38, bottom - 38, middle + 38, bottom)
        d.text(middle, bottom - 12, "metal", "#ffffff", 21, "middle")
        d.text(middle, bottom - 47, gate, anchor="middle")
        for name, x in (("S", left), ("D", right - 48)):
            d.layer("contact", x + 11, 390, x + 37, 450)
            d.layer("ohmic", x, 450, x + 48, 490)
            d.text(x + 24, 478, name, "#1f2328", anchor="middle", weight="bold")
        d.text(middle, 722, title, anchor="middle", weight="bold")
        d.text(middle, 750, f"{state} at 0 V", "muted", 22, "middle")

    d.layer("metal1", 10, 356, 58, 390)
    d.layer("metal1", 188, 356, 322, 390)  # This wire connects the two transistors.
    d.layer("metal1", 452, 356, 500, 390)
    d.layer("via1", 240, 322, 270, 356)
    d.layer("metal2", 130, 288, 380, 322)
    d.text(20, 313, "oxide")

    for name, x, y in (
        ("rdl", 355, -46), ("via_rdl", 270, 8), ("metal4", 380, 128), ("via3", 270, 169),
        ("metal3", 380, 203), ("via2", 270, 254), ("metal2", 380, 305), ("via1", 270, 339),
        ("metal1", 500, 373), ("contact", 489, 420),
    ):  # fmt: skip
        d.label(name, x, y)
    d.label("ohmic", 500, 466, 458)
    d.label("AlGaN", 500, 502, 492)
    d.label("2DEG (active)", 500, 518, 525)
    d.label("GaN", 500, 570)
    d.label("AlN", 500, 612)
    d.label("silicon", 500, 657)
    d.text(534, 722, "Not to scale", weight="bold")

    return svg("Cross-section of the FreeGAN layer stack, not to scale", 720, d.shapes)


# --- The tables


def length(value, unit):
    return f"{value:g} {'µm' if unit == 'um' else unit}"


def read_thicknesses():
    """Return {parameter name: text}. A value without a public source gets "(assumed)"."""
    entries = {}
    for path in sorted((REPO / "provenance" / "entries").glob("*.yaml")):
        entries |= {entry["id"]: entry for entry in read_yaml(path.relative_to(REPO))}
    result = {}
    files = ("metal_stack", "logic_hemt", "passives")
    for row in [row for name in files for row in read_yaml(f"params/{name}.yaml")]:
        if row["unit"] not in ("um", "nm"):
            continue
        sources = [entries[name] for name in row["provenance"]]
        assumed = row.get("notes", "").startswith("Assumed")
        assumed |= any(source["method"] == "estimated" for source in sources)
        text = length(row["value"], row["unit"])
        result[row["name"]] = f"{text} (assumed)" if assumed else text
    # The provenance entry of a wire says which metals it has, for example "30 nm of Ni and ...".
    for metal in ("metal1", "metal2"):
        parts = entries[f"stack.{metal}.yuan2022thesis"]["derivation"]
        result[f"stack.{metal}"] += f": {parts}"
    # The registry has the distance from the 2DEG to the silicon. It includes the AlN.
    values = {row["name"]: row["value"] for row in read_yaml("params/metal_stack.yaml")}
    aln = {row["name"]: row["value"] for row in read_yaml("params/logic_hemt.yaml")}
    gan = values["stack.gan"] - aln["epi.nucleation.thickness"] / 1000
    result["gan"] = length(round(gan, 3), "um")
    return result


def table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return ["| " + " | ".join(line) + " |" for line in lines]


def make_tables(layers):
    """Return the Markdown text of the three tables."""
    t = read_thicknesses()
    drawn = {
        "active": f"2DEG under {t['epi.algan.thickness']} of AlGaN",
        "gate_e": f"Tungsten, {t['stack.gate']}, on {t['epi.pgan.thickness']} of p-GaN",
        "gate_d": f"Schottky metal, {t['stack.gate']}",
        "ohmic": f"Metal, {t['stack.ohmic']}",
        "contact": "Metal, through the oxide",
        "metal1": t["stack.metal1"],
        "via1": "Metal, through the oxide",
        "metal2": t["stack.metal2"],
        "via2": "Metal, through the oxide",
        "metal3": f"{t['stack.metal3']}, the same metal as metal2",
        "via3": "Metal, through the oxide",
        "metal4": f"{t['stack.metal4']}, mostly gold",
        "mim_top": f"Metal, on {t['cap_mim.nitride']} of silicon nitride",
        "pad_opening": "Hole in the oxide above the top metal",
    }
    films = [
        ("Oxide above the top metal", t["stack.passivation"], "Protects the chip"),
        ("Oxide between metal3 and metal4", t["stack.oxide4"], "Insulates the wires"),
        ("Oxide between metal2 and metal3", t["stack.oxide3"], "Insulates the wires"),
        ("Oxide between metal1 and metal2", t["stack.oxide2"], "Insulates the wires"),
        ("Silicon nitride of a capacitor", t["cap_mim.nitride"],
         "Lies only between metal1 and mim_top"),
        ("Oxide below metal1", t["stack.oxide1"], "Insulates the wires from the transistors"),
        ("AlGaN barrier", t["epi.algan.thickness"], "Creates the 2DEG in the GaN below it"),
        ("GaN channel and buffer", t["gan"], "The channel carries the current. "
         "The buffer separates it from the silicon."),
        ("AlN nucleation layer", t["epi.nucleation.thickness"], "Lets GaN grow on silicon"),
        ("Silicon substrate", "Not set", "Carries all the other layers"),
    ]  # fmt: skip

    def name_and_number(row):
        number = row["gds"] if row["datatype"] == "0" else f"{row['gds']}/{row['datatype']}"
        return [f"`{row['name']}`", number]

    used = [row for row in layers.values() if row["status"] == "used"]
    reserved = [row for row in layers.values() if row["status"] == "reserved"]
    return "\n".join([
        "### Layers that you can draw today", "",
        *table(["Layer", "GDS", "What it is", "Material and thickness"],
               [[*name_and_number(r), r["purpose"], drawn.get(r["name"], "—")] for r in used]),
        "",
        "### Films that you do not draw", "",
        "The table goes from the top to the bottom. "
        "The mesa etch removes the AlGaN outside `active`.",
        "",
        *table(["Film", "Thickness", "What it does"], films),
        "",
        "### Planned layers", "",
        "These layers have a GDS number, but no design rules. DRC reports an error if you use one.",
        "",
        *table(["Layer", "GDS", "What it is"],
               [[*name_and_number(r), r["purpose"]] for r in reserved]),
    ])  # fmt: skip


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--check", action="store_true", help="only check the files")
    args = parser.parse_args()

    layers = read_layers()
    readme = README.read_text(encoding="utf-8")
    before, rest = readme.split(START)
    after = rest.split(END)[1]
    outputs = {README: f"{before}{START}\n\n{make_tables(layers)}\n\n{END}{after}"}
    for name, theme in THEMES.items():
        outputs[REPO / "docs" / f"layer_stack_{name}.svg"] = draw_stack(theme, layers)
        outputs[REPO / "docs" / f"hemt_top_view_{name}.svg"] = draw_top_view(theme, layers)

    outdated = 0
    for path, text in outputs.items():
        if not args.check:
            path.write_text(text, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            print(f"{path.relative_to(REPO)} is out of date. Run tools/make_layer_stack.py.")
            outdated = 1
    return outdated


if __name__ == "__main__":
    sys.exit(main())
