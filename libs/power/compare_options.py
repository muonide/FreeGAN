#!/usr/bin/env python3
"""Compare other supplies and circuits for the gate driver, and write options.csv.

- "inverters" is the chosen circuit, two inverters, here without its wires.
- "follower" adds an e-mode transistor that pulls the output up. An inverter of the same supply
  drives its gate. The sizes give the same power as the chosen circuit in the off state.

Each option runs in the typical case and in the slowest case. --explain prints the other results of
the README: too much current, a missing logic supply, and the gate voltage of the follower. Run it
in the tool container.
"""

import argparse
import csv
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from simulate import HERE, TOLERANCE, VDR, Case, measure, pulse_test, run

SLOW = Case("ss", 150, 1 - TOLERANCE, 0.48)
FIRST = [("n1", "in", "vss", "e", 18), ("vdd", "n1", "n1", "d", 6)]
INVERTERS = [*FIRST, ("out", "n1", "vss", "e", 288), ("vdr", "out", "out", "d", 36)]
FOLLOWER = [
    *FIRST,
    ("up", "n1", "vss", "e", 36), ("vdr", "up", "up", "d", 12),
    ("vdr", "up", "out", "e", 198), ("out", "n1", "vss", "e", 288), ("vdr", "out", "out", "d", 24),
]  # fmt: skip
OPTIONS = [("inverters", 5.0), ("inverters", 6.0), ("inverters", VDR), ("follower", VDR)]


def subcircuit(transistors):
    lines = [".subckt gate_driver in out vdd vdr vss sub"]
    for i, (drain, gate, source, kind, width) in enumerate(transistors):
        fingers = max(1, round(width / 18))
        lines.append(f"X{i} {drain} {gate} {source} sub hemt_{kind} w={width}u nf={fingers}")
    return "\n".join([*lines, ".ends"])


def compare(build, name, vdr, case):
    follower = name == "follower"
    lines = pulse_test(case, subcircuit(FOLLOWER if follower else INVERTERS), vdr)
    found = measure(run("ngspice", build, lines, case))
    row = {"circuit": name, "driver_supply_V": vdr, "corner": case.corner, "temp_C": case.temp}
    names = ("out_high_drop_V", "drain_on_V", "delay_on_ns", "fall_ns", "power_off_mW")
    row |= {key: f"{found[key]:.2f}" for key in names}
    return row


def follower_gate(build, case):
    """Return the lowest and highest gate-to-source voltage of the follower."""
    driver = subcircuit(FOLLOWER).replace("vss sub\n", "vss sub\nEprobe n2 0 up out 1\n", 1)
    # run() records the net n1, so give this name to the probe.
    driver = driver.replace("n1", "gate2").replace("n2", "n1")
    found = run("ngspice", build, pulse_test(case, driver), case)[2]
    return found.min(), found.max()


def explain(build):
    circuit = subcircuit(INVERTERS)
    found = measure(run("ngspice", build, pulse_test(SLOW, circuit, current=0.1), SLOW))
    print(f"Slowest case with 0.1 A: drain voltage {found['drain_on_V']:.1f} V when on")
    high = Case(supply=1 + TOLERANCE)
    found = measure(run("ngspice", build, pulse_test(high, circuit, current=0.5), high))
    print(f"Highest supply with 0.5 A: gate voltage up to {found['gate_max_V']:.1f} V")
    lines = pulse_test(Case(), circuit)
    lines = [
        "Vvdd vdd0 0 0" if x.startswith("Vvdd") else "Vin in 0 0" if x.startswith("Vin") else x
        for x in lines
    ]
    out = run("ngspice", build, lines, Case())[3]
    print(f"Logic supply missing, input low: output of the driver {np.median(out):.1f} V")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--explain", action="store_true", help="print the other results")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"
    if args.explain:
        explain(args.build)
        for case in (Case(), SLOW):
            low, high = follower_gate(args.build, case)
            print(f"Follower, {case.corner}: gate-to-source voltage {low:.1f} V to {high:.1f} V")
        return
    jobs = [(*option, case) for option in OPTIONS for case in (Case(), SLOW)]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(lambda job: compare(args.build, *job), jobs))
    with open(HERE / "options.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print("  ".join(f"{value!s:>9}" for value in row.values()))


if __name__ == "__main__":
    main()
