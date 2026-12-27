#!/usr/bin/env python3
"""Test C: predict the flip-flop, the latch, and the logic gates that MIT measured.

The script writes two files next to this script. sequential.md explains the test.

- predicted_setup.csv: setup time of the flip-flop against the temperature
- predicted_levels.csv: output voltage of each circuit for each input

Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import itertools
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "libs" / "stdcell"))
from cells import MIT, PUBLISHED, Cell, Gate, netlist  # noqa: E402
from characterize import CORNERS, Bench, NoEdgeError, edges, setup_hold  # noqa: E402

SLEW = 0.4  # ns from 30 % to 70 %, so an edge takes 1 ns from 0 V to 5 V


def gate(out, *stacks):
    return Gate(out, stacks, *MIT)


# The schematic of the logic unit is not published. This one uses inverters and NOR gates only.
LOGIC = (
    Cell("nand", ("a", "b"), ("y",), (gate("y", ("a", "b")),)),
    Cell("nor", ("a", "b"), ("y",), (gate("y", ("a",), ("b",)),)),
    Cell("alu", ("a", "b"), ("y_xor", "y_gt"), (
        gate("an", ("a",)), gate("bn", ("b",)),
        gate("y_gt", ("an",), ("b",)), gate("lt", ("bn",), ("a",)),
        gate("xnor", ("y_gt",), ("lt",)), gate("y_xor", ("xnor",)),
    )),
)  # fmt: skip


def setup(osdi, circuit, corner, temp):
    """Return (setup time, delay from the clock to Q) in ns, or None if it does not work."""
    bench = Bench(osdi, circuit, corner, temp)
    try:
        return setup_hold(bench, "mit_dff", True, SLEW, SLEW, hold=False, high=10.0)[:2]
    except NoEdgeError:
        return None


def logic_levels(osdi, cell, corner, temp):
    """Return [(output, inputs, volts)] for the four input values."""
    # The bench reads the pin order from the netlist, and KLayout writes ".SUBCKT".
    text = netlist(cell).replace(".subckt", ".SUBCKT").replace(" sub", " SUB")
    bench = Bench(osdi, text, corner, temp)
    rows = []
    for a, b in itertools.product((0, 1), repeat=2):
        nets = {"a": "a", "b": "b"} | {out: out for out in cell.outputs}
        lines = [bench.call(cell.name, nets), f"Va a 0 {5 * a}", f"Vb b 0 {5 * b}"]
        found = bench.run(lines, "op", " ".join(f"v({out})" for out in cell.outputs))
        values = np.atleast_1d(found)[-len(cell.outputs) :]
        rows += [(out, f"A={a} B={b}", v) for out, v in zip(cell.outputs, values, strict=True)]
    return rows


def stored_levels(osdi, name, circuit, corner, temp):
    """Return the two levels of the latch or the flip-flop, after it stored a 1 and a 0."""
    bench = Bench(osdi, circuit, corner, temp)
    lines = [bench.call(name, {net: net for net in ("d", "clk", "q")}), "Cload q 0 0.1p"]
    lines += [f"Vd d 0 {edges([(2, 5), (60, 0)], SLEW)}"]
    lines += [f"Vclk clk 0 {edges([(20, 5), (40, 0), (80, 5), (100, 0)], SLEW)}"]
    rows = bench.run(lines, "tran 20p 100n 0 200p", "v(q)")
    t, q = rows[:, 0] * 1e9, rows[:, 1]
    return [
        ("q", f"stored {bit}", float(np.interp(time, t, q))) for bit, time in ((1, 38), (0, 97))
    ]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    wired = {c.name: (HERE / f"{c.name}_wires.cir").read_text("utf-8") for c in PUBLISHED}

    temps = (25, 50, 100, 150, 200, 250, 300)
    jobs = [("tt", t) for t in temps] + list(itertools.product(CORNERS[1:], (25, 150, 300)))
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        bare = "\n".join(x for x in wired["mit_dff"].splitlines() if not x.startswith("C"))
        jobs = [(wired["mit_dff"], "yes", *job) for job in jobs] + [(bare, "no", "tt", 25)]
        times = list(pool.map(lambda job: setup(osdi, job[0], *job[2:]), jobs))

        states = list(itertools.product(CORNERS, (25, 150, 300)))
        tasks = [(cell, *s) for cell in LOGIC for s in states]
        found = pool.map(lambda task: logic_levels(osdi, *task), tasks)
        levels = [
            (t[0].name, *t[1:], *r) for t, rows in zip(tasks, found, strict=True) for r in rows
        ]
        tasks = [(name, *s) for name in wired for s in states]
        found = pool.map(lambda x: stored_levels(osdi, x[0], wired[x[0]], *x[1:]), tasks)
        levels += [(*t, *r) for t, rows in zip(tasks, found, strict=True) for r in rows]

    with open(args.out / "predicted_setup.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["corner", "wires", "temp_C", "setup_ns", "clock_to_q_ns"])
        for (_, wires, corner, temp), found in zip(jobs, times, strict=True):
            row = [f"{value:.3f}" for value in found] if found else ["fails", "fails"]
            writer.writerow([corner, wires, temp, *row])
            print(corner, f"wires: {wires}", f"{temp} C", *row)
    with open(args.out / "predicted_levels.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["circuit", "corner", "temp_C", "output", "state", "volts"])
        writer.writerows([*row[:-1], f"{row[-1]:.3f}"] for row in levels)
    for row in levels:
        if row[1:3] == ("tt", 300):
            print(*row)


if __name__ == "__main__":
    main()
