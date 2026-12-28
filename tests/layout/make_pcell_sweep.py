"""Place each Pcell with many sizes. KLayout runs this script, see run_layout_tests.py.

    klayout -b -r tests/layout/make_pcell_sweep.py -rd folder=/tmp/sweep

For each Pcell, the script writes one layout and the netlist that LVS must find in it. The sizes
are the ends of each range, and random values between them. The same seed gives the same sizes.
"""

import random
import sys
from pathlib import Path

import pya

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcells"))
import freegan_pcells as pcells  # noqa: E402

COUNT = 64
SEED = 1
LOGIC = {"wf": 18.0, "nf": 2, "l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
POWER = {"wf": 50.0, "nf": 20, "l": 1.3, "lgs": 0.75, "lgd": 4.0, "wbar": 20.0}
# The default sizes, their limits, the space between two devices, and the power option.
DEVICES = {
    "hemt_e": (LOGIC, pcells.LIMITS, 5, False),
    "hemt_d": (LOGIC, pcells.LIMITS, 5, False),
    "hemt_p": (POWER, pcells.POWER_LIMITS, pcells.RULES["HV.5"], True),
}


def sizes(default, limits):
    """Return COUNT sets of sizes."""
    ranges = {**limits, "nf": (1, pcells.MAX_FINGERS)}
    lowest = {name: low for name, (low, _) in ranges.items()}
    highest = {name: high for name, (_, high) in ranges.items()}
    result = [default, lowest, highest]
    for name, ends in ranges.items():
        result += [{**default, name: end} for end in ends]
    generator = random.Random(SEED)
    while len(result) < COUNT:
        one = {
            name: pcells.snap(generator.uniform(low, high)) for name, (low, high) in limits.items()
        }
        # Most random devices have few fingers, to keep the layout small.
        result.append({**one, "nf": generator.randint(1, 12)})
    return result


def make(device, folder):
    default, limits, space, power = DEVICES[device]
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    top = layout.create_cell(f"sweep_{device}")
    labels = top.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    pins, lines = [], []
    y = 0.0
    for i, one in enumerate(sizes(default, limits)):
        cell = layout.create_cell(device, "FreeGaN", one)
        # Use all eight rotations and mirrored forms. Stack the devices without overlap.
        turn = pya.DTrans(i % 8, False, 0, 0) if i % 8 < 4 else pya.DTrans(i % 4, True, 0, 0)
        outline = cell.dbbox().transformed(turn)
        place = pya.DTrans(0, pcells.snap(y - outline.bottom)) * turn
        top.insert(pya.DCellInstArray(cell, place))
        y = pcells.snap(y + outline.height() + space)
        for terminal, box in pcells.metal_bars(**one, power=power).items():
            center = place * box.center()
            labels.insert(pya.DText(f"{terminal}{i}", pya.DTrans(center.x, center.y)))
        nets = [f"d{i}", f"g{i}", f"s{i}"]
        pins += nets
        width = pcells.snap(one["wf"] * one["nf"])
        lines.append(
            f"X{i} {' '.join(nets)} sub {device} w={width}u l={one['l']}u "
            f"lgs={one['lgs']}u lgd={one['lgd']}u nf={one['nf']}"
        )
    layout.write(str(folder / f"{device}.gds"))
    ports = "\n".join(f"+ {pin}" for pin in [*pins, "sub"])
    netlist = [f"* {len(lines)} sizes of {device}", f".subckt sweep_{device}", ports, *lines]
    (folder / f"{device}.cir").write_text("\n".join([*netlist, ".ends", ""]), encoding="utf-8")


def make_passive(device, limits, bars, folder):
    """Do the same for the resistor or the capacitor."""
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    top = layout.create_cell(f"sweep_{device}")
    sizes = [{"w": w, "l": l} for w in limits["w"] for l in limits["l"]]  # noqa: E741
    generator = random.Random(SEED)
    while len(sizes) < COUNT:
        sizes.append({k: pcells.snap(generator.uniform(*ends)) for k, ends in limits.items()})
    pins, lines = [], []
    y = 0.0
    for i, one in enumerate(sizes):
        cell = layout.create_cell(device, "FreeGaN", one)
        turn = pya.DTrans(i % 8, False, 0, 0) if i % 8 < 4 else pya.DTrans(i % 4, True, 0, 0)
        outline = cell.dbbox().transformed(turn)
        place = pya.DTrans(0, pcells.snap(y - outline.bottom)) * turn
        top.insert(pya.DCellInstArray(cell, place))
        y = pcells.snap(y + outline.height() + 5)
        for terminal, box in bars(**one).items():
            layer = "metal2_label" if (device, terminal) == ("cap_mim", "p") else "metal1_label"
            center = place * box.center()
            text = pya.DText(f"{terminal}{i}", pya.DTrans(center.x, center.y))
            top.shapes(layout.layer(pcells.LAYERS[layer])).insert(text)
        pins += [f"p{i}", f"n{i}"]
        lines.append(f"X{i} p{i} n{i} sub {device} w={one['w']}u l={one['l']}u")
    layout.write(str(folder / f"{device}.gds"))
    ports = "\n".join(f"+ {pin}" for pin in [*pins, "sub"])
    netlist = [f"* {len(lines)} sizes of {device}", f".subckt sweep_{device}", ports, *lines]
    (folder / f"{device}.cir").write_text("\n".join([*netlist, ".ends", ""]), encoding="utf-8")


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for device in DEVICES:
        make(device, folder)
    make_passive("res_2deg", pcells.RESISTOR_LIMITS, pcells.resistor_bars, folder)
    make_passive("cap_mim", pcells.CAPACITOR_LIMITS, pcells.capacitor_bars, folder)


main(globals()["folder"])
