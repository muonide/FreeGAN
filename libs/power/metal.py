#!/usr/bin/env python3
"""Find the resistance of the metal1 in the 1 mm power transistor, and write hemt_p_wires.cir.

The model card of hemt_p ends at the contacts. This script adds the fingers and the bars that the
Pcell draws. It cuts each finger into short pieces, puts a part of the transistor between each pair
of pieces, and solves the network. The result is one resistor in the drain and one in the source.

The power stage takes the source current at the right end of the source bar. For the drain, the
script assumes a wide connection along the whole bar, such as a bond pad on the bar.

--table prints the table in docs/power_device.md, and --check compares the two resistors with a
transistor that ngspice simulates in 60 parts.
"""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUTPUT = HERE / "hemt_p_wires.cir"
CARDS = REPO / "models" / "cards"
PIECES = 25  # of each finger
GATE = 7  # V, the gate voltage of the on-resistance


def values(name):
    """Return {name: value} of a file in params/."""
    rows = yaml.safe_load((REPO / "params" / name).read_text(encoding="utf-8"))
    return {row["name"]: row["value"] for row in rows}


def sheet():
    """Return the sheet resistance of metal1 at 25 °C, and its temperature coefficient in 1/K."""
    stack = values("metal_stack.yaml")
    cold, hot = stack["stack.sheet_metal1"], stack["stack.sheet_metal1_400k"]
    return cold, (hot / cold - 1) / (400 - 298.15)


def on_resistance():
    """Return the on-resistance of the card in ohm*um, at 25 °C and a gate voltage of 7 V."""
    path = REPO / "models" / "fit" / "power" / "summary.json"
    checks = json.loads(path.read_text(encoding="utf-8"))["checks"]
    return 1e3 * checks["100v"][f"ron_ohm_mm_vgs{GATE}_25C"]


def sizes():
    """Return the finger width, the number of fingers, and the bar width of gate_driver.py."""
    # That script runs only in KLayout, so read its text.
    line = re.search(r"^POWER = .*$", (HERE / "gate_driver.py").read_text("utf-8"), re.M)[0]
    size = {name: float(value) for name, value in re.findall(r'"(\w+)": ([\d.]+)', line)}
    return size["wf"], int(size["nf"]), size["wbar"]


def branches(wf, nf, bar, square, ends, pieces=PIECES):
    """Return the metal as [(node, node, ohm)], and the pairs of nodes with a transistor.

    ends has the connection of the source bar and of the drain bar: "end" or "wide". The nodes "s"
    and "d" are the terminals.
    """
    rules = values("design_rules.yaml")
    contact, space = rules["drc.oh.1"], rules["drc.hv.6"]
    pitch = contact + rules["drc.fit.4"] + rules["drc.fit.5"] + rules["drc.fit.6"]
    step, right = wf / pieces, nf * pitch + contact / 2
    metal = []
    # The source bar is below the fingers, and the drain bar is above them.
    for side, gap in (("s", space), ("d", space + rules["drc.ge.3"])):
        fingers = range(side == "d", nf + 1, 2)
        for i in fingers:
            nodes = [(side, i, k) for k in range(pieces)]
            nodes = nodes if side == "s" else nodes[::-1]
            metal.append(((side, i), nodes[0], square * (gap + step / 2) / contact))
            metal += [(a, b, square * step / contact)
                      for a, b in zip(nodes, nodes[1:], strict=False)]  # fmt: skip
        metal += [((side, i), (side, i + 2), square * 2 * pitch / bar) for i in fingers[:-1]]
        if ends[side] == "end":
            metal.append(((side, fingers[-1]), side, square * (right - fingers[-1] * pitch) / bar))
        else:
            # The current crosses half of the bar on average.
            metal += [((side, i), side, square * bar / 2 / (2 * pitch)) for i in fingers]
    pairs = [(("d", i + 1 - i % 2, k), ("s", i + i % 2, k))
             for i in range(nf) for k in range(pieces)]  # fmt: skip
    return metal, pairs


def solve(wf, nf, bar, square, ends, ron):
    """Return the resistance of the source metal and of the drain metal, in ohm.

    Each one is the power in this metal divided by the square of the current.
    """
    metal, pairs = branches(wf, nf, bar, square, ends)
    parts = [*metal, *((d, s, ron / (wf / PIECES)) for d, s in pairs)]
    index = {}
    for a, b, _ in parts:
        index.setdefault(a, len(index))
        index.setdefault(b, len(index))
    matrix = np.zeros((len(index), len(index)))
    for a, b, ohm in parts:
        i, j = index[a], index[b]
        matrix[i, i] += 1 / ohm
        matrix[j, j] += 1 / ohm
        matrix[i, j] -= 1 / ohm
        matrix[j, i] -= 1 / ohm
    # 1 A goes into the drain and out of the source.
    keep = [i for i in range(len(index)) if i != index["s"]]
    current, voltage = np.zeros(len(index)), np.zeros(len(index))
    current[index["d"]] = 1
    voltage[keep] = np.linalg.solve(matrix[np.ix_(keep, keep)], current[keep])
    power = {"s": 0.0, "d": 0.0}
    for a, b, ohm in metal:
        power[a[0]] += (voltage[index[a]] - voltage[index[b]]) ** 2 / ohm
    return power["s"], power["d"]


def subcircuit():
    """Return the netlist of the transistor in the power stage, with its metal."""
    square, slope = sheet()
    wf, nf, bar = sizes()
    source, drain = solve(wf, nf, bar, square, {"s": "end", "d": "wide"}, on_resistance())
    return "\n".join([
        "* The power transistor of the power stage with its metal1. Made by metal.py. Do not edit",
        "* this file. Include hemt_p.lib too.",
        ".subckt hemt_p_wires d g s b",
        f"Xpower dx g sx b hemt_p w={wf * nf:g}u nf={nf}",
        f"Rdrain d dx metal1 R={drain:.3f}",
        f"Rsource sx s metal1 R={source:.3f}",
        f".model metal1 r (tc1={slope:.3g} tnom=25)",
        ".ends",
        "",
    ])  # fmt: skip


def table():
    """Print the resistance that metal1 adds, for some sizes."""
    ron, (square, _), bar = on_resistance(), sheet(), sizes()[2]
    for wf in (25, 50, 100):
        base = ron / (wf * 20)
        added = [sum(solve(wf, 20, bar, square, {"s": s, "d": d}, ron)) / base
                 for s, d in (("wide", "wide"), ("end", "wide"), ("end", "end"))]  # fmt: skip
        print(f"{wf:4} um x 20: {base:5.2f} ohm, metal1 adds", *(f"{x:.0%}" for x in added))


def compare(build):
    """Compare the two resistors with a transistor that has 3 parts in each finger.

    Return [(gate voltage, drain voltage, currents in mA)], for the 60 parts, the two resistors,
    and no metal.
    """
    square, _ = sheet()
    wf, nf, bar = sizes()
    metal, pairs = branches(wf, nf, bar, square, {"s": "end", "d": "wide"}, pieces=3)

    def node(name):
        return name if isinstance(name, str) else "n" + "_".join(map(str, name))

    parts = [f"R{i} {node(a)} {node(b)} {ohm:g}" for i, (a, b, ohm) in enumerate(metal)]
    parts += [f"X{i} {node(d)} g {node(s)} 0 hemt_p w={wf / 3:g}u nf=1"
              for i, (d, s) in enumerate(pairs)]  # fmt: skip
    lumped = [subcircuit().split("\n", 2)[2], "X1 d g s 0 hemt_p_wires"]
    results = []
    for vgs, vds in ((6.5, 0.3), (6.5, 1), (6.5, 5), (4, 1), (4, 5)):
        found = []
        for lines in (parts, lumped, [f"X1 d g s 0 hemt_p w={wf * nf:g}u nf={nf}"]):
            deck = ["* metal", f".include {CARDS}/ngspice/hemt_p.lib", *lines, f"Vg g 0 {vgs}"]
            deck += [f"Vd d 0 {vds}", "Vs s 0 0", ".options temp=25 gmin=1e-11", ".control"]
            deck += [f"pre_osdi {build.resolve() / 'mvsg.osdi'}", "set wr_singlescale"]
            deck += [f"dc Vd {vds} {vds} 1", "wrdata out.txt i(Vs)", ".endc", ".end", ""]
            with tempfile.TemporaryDirectory() as folder:
                Path(folder, "deck.cir").write_text("\n".join(deck), encoding="utf-8")
                subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True)
                found.append(1e3 * np.loadtxt(Path(folder, "out.txt"), ndmin=2)[0, 1])
        results.append((vgs, vds, found))
    return results


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--table", action="store_true", help="print the table, and write no file")
    parser.add_argument("--check", type=Path, metavar="BUILD", help="directory with mvsg.osdi")
    args = parser.parse_args()
    if args.table:
        table()
    elif args.check:
        print(" gate   drain  60 parts  two resistors  no metal (mA)")
        for vgs, vds, found in compare(args.check):
            print("{:3} V  {:4} V{:10.1f}{:15.1f}{:10.1f}".format(vgs, vds, *found))
    else:
        OUTPUT.write_text(subcircuit(), encoding="utf-8")
        print(subcircuit())


if __name__ == "__main__":
    main()
