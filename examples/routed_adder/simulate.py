#!/usr/bin/env python3
"""Simulate the routed adder with the wires from OpenROAD.

The test is the same as in examples/adder/simulate.py: the adder adds 255 and 0, and then the carry
input changes, so that the carry goes through all bits. Run place_and_route.py first, as in the
README. The supply lines have no resistance here. OpenROAD reports their voltage drop.
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "examples" / "adder"), str(REPO / "platform")]
from simulate import BITS, HALF, VDD, cross, model_cards, run  # noqa: E402
from spef_to_spice import convert  # noqa: E402

START, STOP, END = 5, 30, 55  # ns


def simulate(osdi, base):
    """Return the results of the typical case at 25 °C."""
    circuit = convert(base)
    ports = next(line for line in circuit.splitlines() if line.startswith(".subckt")).split()[2:]
    nets = {"vdd": "supply", "gnd": "0", "sub": "0"}
    lines = [model_cards("tt"), circuit, f"Vdd supply 0 {VDD}"]
    lines.append(f"Xadder {' '.join(nets.get(port, port) for port in ports)} {base.name}")
    lines += [f"Va{i} a_{i}_ 0 {VDD}\nVb{i} b_{i}_ 0 0" for i in range(BITS)]
    steps = [(START, 0, VDD), (STOP, VDD, 0)]
    ramps = " ".join(f"{t - 0.5}n {old} {t + 0.5}n {new}" for t, old, new in steps)
    lines.append(f"Vci ci 0 PWL(0 0 {ramps})")
    outputs = [*(f"s_{i}_" for i in range(BITS)), "co"]
    lines += [f"C{name} {name} 0 0.1p" for name in outputs]
    lines.append(".options temp=25 method=gear")
    nodes = " ".join(f"v({name})" for name in outputs)
    # ngspice sometimes stops early with a too small time step. Other settings then help.
    for reltol, step in ((3e-4, 100), (1e-3, 80), (1e-4, 60), (2e-3, 40)):
        options = [*lines, f".options reltol={reltol}"]
        rows = run(osdi, options, f"tran 20p {END}n 0 {step}p", f"{nodes} i(Vdd)")
        if rows[-1, 0] > 0.99e-9 * END:
            break
    else:
        raise RuntimeError(f"ngspice stopped at {rows[-1, 0] * 1e9:.1f} ns")
    t, v, current = rows[:, 0] * 1e9, rows[:, 1:-1], -rows[:, -1]

    def value(time):
        k = np.searchsorted(t, time)
        return sum(int(v[k, i] > HALF) << i for i in range(BITS + 1))

    good = [value(START - 1), value(STOP - 1), value(END - 0.1)] == [255, 256, 255]
    delays = []
    for i in range(BITS + 1):
        for time, up in ((START, i == BITS), (STOP, i != BITS)):
            delays.append((cross(t, v[:, i], HALF, time, up) or np.inf) - time)
    power = current[np.searchsorted(t, START - 1)] * VDD * 1e3
    return {"works": good, "delay_ns": round(max(delays), 2), "power_mW": round(power, 0)}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--base", type=Path, default=REPO / "build/adder8/adder8")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"
    result = simulate((args.build / "mvsg.osdi").resolve(), args.base.resolve())
    print(" ".join(f"{key}={value}" for key, value in result.items()))
    return 0 if result["works"] else 1


if __name__ == "__main__":
    sys.exit(main())
