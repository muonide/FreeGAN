#!/usr/bin/env python3
"""Simulate the 8-bit adder with its wires and the resistance of its supply lines.

The script builds the adder from eight copies of full_adder_wires.cir. It splits each rail at every
transistor, and gives each piece the resistance of the metal. The supply comes in at the bottom of
the four vertical lines, as in the layout. It writes results.csv.

Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "libs" / "stdcell"))
from characterize import HALF, cross, model_cards  # noqa: E402

BITS = 8
VDD = 5.0
ROW_STEP = 54.7  # um, from adder.py
ROW_WIDTH = 218.0  # um, from the left end of a rail to its right end
RAIL = 5.0  # um
TRUNK = 20.0  # um, the width of each vertical line
CARRY = 4.0  # fF, the wire from one row to the next, from tech/pex/solve_capacitance.py
CASES = [("tt", 25, TRUNK, 2), ("tt", -40, TRUNK, 2), ("tt", 150, TRUNK, 2)]
CASES += [(corner, 25, TRUNK, 2) for corner in ("ff", "ss", "fs", "sf")]
CASES += [("ff", -40, TRUNK, 2), ("ss", 150, TRUNK, 2), ("sf", 150, TRUNK, 2)]
CASES += [("tt", 25, 5.0, 2), ("tt", 25, 5.0, 1), ("ff", -40, 5.0, 1)]


def sheet_resistance():
    rows = yaml.safe_load((REPO / "params" / "metal_stack.yaml").read_text(encoding="utf-8"))
    values = {row["name"]: float(row["value"]) for row in rows}
    return values["stack.sheet_metal1"], values["stack.sheet_metal2"]


def full_adder(metal1):
    """Return the row with a resistance in its rails, and its pins."""
    text = (HERE / "full_adder_wires.cir").read_text(encoding="utf-8")
    # ngspice connects every node with the name "gnd" to the node 0, which would remove the
    # resistance of the ground rail. So use another name.
    text = re.sub(r"\bgnd\b", "vss", text)
    found = re.findall(r"^\* device instance \S+ r0 \*1 ([\d.-]+),\S+ \S+\n(X.*)$", text, re.M)
    lines = [line for line in text.splitlines() if re.match(r"C\d+ ", line)]
    taps = {"vdd": set(), "vss": set()}
    for x, line in found:
        name, drain, gate, source, *rest = line.split()
        x = float(x)
        if drain == "vdd":
            taps["vdd"].add(x)
            drain = f"vdd_{x:g}"
        if source == "vss":
            taps["vss"].add(x)
            source = f"vss_{x:g}"
        lines.append(" ".join([name.replace("$", ""), drain, gate, source, *rest]))
    # The capacitance of a rail stays at its left end. It does not matter for a DC voltage.
    for net, places in taps.items():
        nodes = [(-1.05, net), *((x, f"{net}_{x:g}") for x in sorted(places))]
        nodes.append((ROW_WIDTH - 1.05, f"{net}_r"))
        for i, ((x1, one), (x2, two)) in enumerate(zip(nodes, nodes[1:], strict=False)):
            ohms = max(metal1 * (x2 - x1) / RAIL, 1e-4)
            lines.append(f"R{net}{i} {one} {two} {ohms:.5f}")
    pins = "a b ci s co vdd vdd_r vss vss_r SUB"
    return "\n".join([f".subckt full_adder {pins}", *lines, ".ends"])


def deck(corner, temp, trunk, sides, sources, metals):
    """Return the lines of the adder, with its supply."""
    metal1, metal2 = metals
    lines = [model_cards(corner), full_adder(metal1), f"Vdd supply 0 {VDD}"]
    ohms = metal2 * ROW_STEP / trunk
    for i in range(BITS):
        carry_in = "ci" if i == 0 else f"c{i}"
        carry_out = "co" if i == BITS - 1 else f"c{i + 1}"
        rails = f"vl{i} vr{i} gl{i} gr{i}"
        lines.append(f"Xbit{i} a{i} b{i} {carry_in} s{i} {carry_out} {rails} 0 full_adder")
        if i < BITS - 1:
            lines.append(f"Cc{i} {carry_out} 0 {CARRY}f")
        for net, outside in (("v", "supply"), ("g", "0")):
            for side in "lr"[:sides]:
                below = f"{net}{side}{i - 1}" if i else outside
                lines.append(f"R{net}{side}{i} {below} {net}{side}{i} {ohms:.5f}")
    # Each output drives one more gate.
    lines += [f"Cs{i} s{i} 0 0.1p" for i in range(BITS)] + ["Cco co 0 0.1p"]
    return [*lines, *sources, f".options temp={temp} method=gear"]


def run(osdi, lines, analysis, outputs):
    with tempfile.TemporaryDirectory() as folder:
        control = [".control", f"pre_osdi {osdi}", "set wr_singlescale", "set numdgt=8", analysis]
        text = ["* adder", *lines, *control, f"wrdata out.txt {outputs}", ".endc", ".end", ""]
        Path(folder, "deck.cir").write_text("\n".join(text), encoding="utf-8")
        result = subprocess.run(
            ["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, text=True, timeout=900
        )
        out = Path(folder, "out.txt")
        if not out.exists():
            raise RuntimeError(result.stdout[-1500:] + result.stderr[-1500:])
        return np.atleast_2d(np.loadtxt(out))


def simulate(osdi, metals, corner, temp, trunk, sides):
    """Add 255 + 0 with a changing carry, so that the carry goes through all bits."""
    slow = 3 if corner in ("ss", "fs") or temp > 100 else 1
    start, stop, end = 5, 5 + 25 * slow, 5 + 50 * slow
    sources = [f"Va{i} a{i} 0 {VDD}\nVb{i} b{i} 0 0" for i in range(BITS)]
    sources += [
        f"Vci ci 0 PWL(0 0 {start - 0.5}n 0 {start + 0.5}n 5 {stop - 0.5}n 5 {stop + 0.5}n 0)"
    ]
    lines = deck(corner, temp, trunk, sides, sources, metals)
    nodes = [f"v(s{i})" for i in range(BITS)] + ["v(co)", "i(Vdd)"]
    far = BITS - 1  # the row that is farthest from the supply
    taps = sorted(set(re.findall(r"(?:vdd|vss)_[\d.]+(?= )", lines[1])))
    nodes += [f"v(xbit{far}.{tap})" for tap in taps]
    # ngspice sometimes stops early with a too small time step. Other settings then help.
    for reltol, step in ((3e-4, 100), (1e-3, 80), (1e-4, 60), (2e-3, 40)):
        options = [*lines, f".options reltol={reltol}"]
        rows = run(osdi, options, f"tran 20p {end}n 0 {step}p", " ".join(nodes))
        t, v = rows[:, 0] * 1e9, rows[:, 1:]
        if t[-1] > 0.99 * end:
            break
    else:
        raise RuntimeError(f"{corner} {temp}: ngspice stopped at {t[-1]:.1f} ns")

    def value(time):
        k = np.searchsorted(t, time)
        return sum(int(v[k, i] > HALF) << i for i in range(BITS + 1))

    good = [value(start - 1), value(stop - 1), value(end - 0.1)] == [255, 256, 255]
    half = [(HALF, start, True), (HALF, stop, False)]
    carry = [cross(t, v[:, BITS], level, when, up) for level, when, up in half]
    top = [cross(t, v[:, BITS - 1], level, when, not up) for level, when, up in half]
    delays = [x - when for x, when in zip(carry + top, (start, stop) * 2, strict=True) if x]
    before = np.searchsorted(t, start - 1)
    current = -v[:, BITS + 1]
    ends = v[before, BITS + 2 :]
    is_supply = np.array([tap.startswith("vdd") for tap in taps])
    outputs = v[before, : BITS + 1]
    return {
        "corner": corner, "temp_C": temp, "trunk_um": trunk, "sides": sides, "works": good,
        "delay_ns": round(max(delays), 2) if len(delays) == 4 else "none",
        "current_mA": round(current[before] * 1e3, 1),
        "power_mW": round(current[before] * VDD * 1e3, 0),
        "supply_drop_V": round(VDD - ends[is_supply].min(), 3),
        "ground_rise_V": round(ends[~is_supply].max(), 3),
        "output_low_V": round(outputs[outputs < HALF].max(), 3),
    }  # fmt: skip


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--out", type=Path, default=HERE / "results.csv")
    parser.add_argument("--first", action="store_true", help="run only the typical case")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    metals = sheet_resistance()
    cases = CASES[:1] if args.first else CASES
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(lambda case: simulate(osdi, metals, *case), cases))
    if not args.first:
        with open(args.out, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    for row in rows:
        print(" ".join(f"{key}={value}" for key, value in row.items()))


if __name__ == "__main__":
    main()
