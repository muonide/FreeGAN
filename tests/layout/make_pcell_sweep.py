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
DEFAULT = {"wf": 18.0, "nf": 2, "l": 2.0, "lgs": 2.0, "lgd": 2.0, "wbar": 2.0}
RANGES = {**pcells.LIMITS, "nf": (1, pcells.MAX_FINGERS)}


def sizes():
    """Return COUNT sets of sizes."""
    lowest = {name: low for name, (low, _) in RANGES.items()}
    highest = {name: high for name, (_, high) in RANGES.items()}
    result = [DEFAULT, lowest, highest]
    for name, limits in RANGES.items():
        result += [{**DEFAULT, name: limit} for limit in limits]
    generator = random.Random(SEED)
    while len(result) < COUNT:
        one = {
            name: pcells.snap(generator.uniform(low, high))
            for name, (low, high) in pcells.LIMITS.items()
        }
        # Most random devices have few fingers, to keep the layout small.
        result.append({**one, "nf": generator.randint(1, 12)})
    return result


def make(device, folder):
    layout = pya.Layout()
    layout.dbu = pcells.DBU
    top = layout.create_cell(f"sweep_{device}")
    labels = top.shapes(layout.layer(pcells.LAYERS["metal1_label"]))
    pins, lines = [], []
    y = 0.0
    for i, one in enumerate(sizes()):
        cell = layout.create_cell(device, "FreeGaN", one)
        # Use all eight rotations and mirrored forms. Stack the devices without overlap.
        turn = pya.DTrans(i % 8, False, 0, 0) if i % 8 < 4 else pya.DTrans(i % 4, True, 0, 0)
        outline = cell.dbbox().transformed(turn)
        place = pya.DTrans(0, pcells.snap(y - outline.bottom)) * turn
        top.insert(pya.DCellInstArray(cell, place))
        y = pcells.snap(y + outline.height() + 5)
        for terminal, box in pcells.metal_bars(**one).items():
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


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for device in ("hemt_e", "hemt_d"):
        make(device, folder)


main(globals()["folder"])
