#!/usr/bin/env python3
"""Switch 50 V and 100 V with the card of the 100 V power transistor, in ngspice and Xyce.

The circuit is a double-pulse test. The first pulse charges an inductor through the transistor, and
the second pulse switches the transistor on while this current flows. The test passes if both
simulators finish and agree, and if the energy in the off state is small. First run
models/mvsg/build.sh.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

CARDS = Path(__file__).resolve().parents[2] / "models" / "cards"
TEMPERATURES = (-40, 25, 150)
SUPPLIES = (50, 100)
EDGES = (1, 5)  # Rise and fall time of the gate signal, in ns
STOP = 700
WIDTH = 70  # mm, as in yamashita2018driver
GATE = 7  # V, the gate voltage of the published on-resistance
LIMITS = {"off": 0.05, "on": 0.05, "peak": 0.02}  # Largest relative difference
LEAKAGE = 1e-2  # Largest off-state current, in A/m


def circuit(supply, edge):
    gate = [(0, 0), (50, 0), (50 + edge, GATE), (350, GATE), (350 + edge, 0)]
    gate += [(450, 0), (450 + edge, GATE), (550, GATE), (550 + edge, 0), (STOP, 0)]
    wave = " ".join(f"{t}n {v}" for t, v in gate)
    return [
        f"Vbus bus 0 {supply}",
        "L1 bus d 10u",
        ".model diode d is=1e-12 n=1 rs=0.05 cjo=20p",
        "D1 d bus diode",
        f"Vdrive in 0 PWL({wave})",
        "Rg in g 5",
        "Vsense d dx 0",
        f"X1 dx g 0 0 hemt_p w={WIDTH}m nf=70",
    ]


def simulate(simulator, build, folder, temperature, supply, edge):
    """Run one test. Return the time in ns, drain voltage, and drain current, or a message."""
    table = folder / "out.txt"
    outputs = "V(d) I(Vsense)"
    analysis = f"tran 0.2n {STOP}n 0 0.5n"
    deck = ["* double-pulse test", *circuit(supply, edge)]
    deck += [f".include {CARDS / simulator / 'hemt_p.lib'}"]
    if simulator == "ngspice":
        # The absolute limits of ngspice are for logic. Here they are too small for the charge.
        deck += [f".options temp={temperature} method=gear reltol=3e-4 abstol=1e-8 vntol=1e-5"]
        deck += [".options chgtol=1e-13 gmin=1e-10", ".control", "set wr_singlescale"]
        deck += [f"pre_osdi {build / 'mvsg.osdi'}", analysis, f"wrdata {table} {outputs}", ".endc"]
        command = ["ngspice", "-b", "deck.cir"]
    else:
        deck += [f".options device temp={temperature}", f".{analysis}"]
        deck += [".options timeint method=gear reltol=1e-4"]
        deck += [".options nonlin maxstep=200 searchmethod=2"]
        deck += [f".print tran format=noindex file={table} {outputs}"]
        command = ["Xyce", "-plugin", str(build / "mvsg.so"), "deck.cir"]
    (folder / "deck.cir").write_text("\n".join([*deck, ".end", ""]))
    try:
        run = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return "stopped after 300 s"
    (folder / "log").write_text(run.stdout + run.stderr)
    if not table.exists():
        return f"no output, see {folder / 'log'}"
    rows = [line.split() for line in table.read_text().splitlines()]
    rows = np.array([[float(x) for x in row] for row in rows if row and row[0][0] in "-0123456789"])
    if not len(rows) or not np.isfinite(rows).all() or rows[-1, 0] < 0.999e-9 * STOP:
        return f"did not finish, see {folder / 'log'}"
    time, voltage, current = rows[:, :3].T
    return time * 1e9, voltage, current


def measure(time, voltage, current):
    """Return the energies in uJ, the peak current in A, and the off-state current in A/m."""

    def energy(start, stop):
        part = (time >= start) & (time <= stop)
        return 1e-3 * np.trapezoid((voltage * current)[part], time[part])

    off = (time > 440) & (time < 449)
    return {
        "off": energy(345, 440),
        "on": energy(448, 500),
        # The capacitive current makes a short peak at the edge. So this is the inductor current.
        "peak": np.interp(345, time, current),
        "leakage": abs(np.mean(current[off])) / (WIDTH * 1e-3),
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi and mvsg.so")
    parser.add_argument("--out", type=Path, help="keep the netlists and results in this directory")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    args = parser.parse_args()
    build = args.build.resolve()
    for name in ("mvsg.osdi", "mvsg.so"):
        if not (build / name).exists():
            parser.error(f"{build / name} does not exist. Run models/mvsg/build.sh first.")
    os.environ["OMP_NUM_THREADS"] = "1"
    out = (args.out or Path(tempfile.mkdtemp(prefix="power_"))).resolve()
    tests = [(t, v, e) for t in TEMPERATURES for v in SUPPLIES for e in EDGES]

    def run(job):
        test, simulator = job
        folder = out / f"{test[0]}C_{test[1]}V_{test[2]}ns_{simulator}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "out.txt").unlink(missing_ok=True)
        return simulate(simulator, build, folder, *test)

    jobs = [(test, simulator) for test in tests for simulator in ("ngspice", "xyce")]
    with ThreadPoolExecutor(args.jobs) as pool:
        tables = list(pool.map(run, jobs))

    failures = 0
    for (temp, supply, edge), *pair in zip(tests, tables[::2], tables[1::2], strict=True):
        found = [
            f"{s} {t}" for s, t in zip(("ngspice", "Xyce"), pair, strict=True) if type(t) is str
        ]
        if found:
            passed, message = False, "; ".join(found)
        else:
            a, b = (measure(*table) for table in pair)
            passed = all(abs(a[n] / b[n] - 1) <= limit for n, limit in LIMITS.items())
            passed &= max(a["leakage"], b["leakage"]) <= LEAKAGE
            message = ", ".join(f"{n} {a[n]:.3g} and {b[n]:.3g}" for n in a)
        failures += not passed
        name = f"{supply} V, {edge} ns, {temp} C"
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {message}")
    print("Each pair is ngspice and Xyce: energy (uJ), current (A), and leakage (A/m).")
    print(f"{len(tests) - failures} of {len(tests)} passed. Netlists and logs: {out}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
