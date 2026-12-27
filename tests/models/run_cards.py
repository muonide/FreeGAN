#!/usr/bin/env python3
"""Run the fitted cards in ngspice and Xyce at -40, 25, and 150 degrees C.

The circuits are a transfer curve, an output curve, an inverter, and a 7-stage ring oscillator
at 5 V. The test passes if both simulators finish and agree. First run models/mvsg/build.sh.
With --corners, the script runs the four outer corners of the v0.1 pair instead.

The load of each inverter is the d-mode card. The sizes are those of the ring oscillators in
yuan2022thesis: 36/2 um for the switch, and 12/2 um for the load.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from run_mvsg import period

CARDS = Path(__file__).resolve().parents[2] / "models" / "cards"
TEMPERATURES = (-40, 25, 150)
STAGES = 7

LOAD = "hemt_d"
CORNERS = ("ff", "ss", "fs", "sf")


def inverter(card, i, vin, vout):
    return [
        f"Xe{i} {vout} {vin} 0 0 {card} w=36u",
        f"Xd{i} vdd {vout} {vout} 0 {LOAD} w=12u",
    ]


def circuits(card):
    """Return {name: (netlist lines, analysis, outputs)}."""
    gate, sweep = ("1", "-4 1") if card == LOAD else ("5", "0 5")
    device = [f"X1 d g 0 0 {card} w=100u"]
    ring = ["Vdd vdd 0 PWL(0 0 1n 5)", "Istart 0 n0 PULSE(0 1m 1.1n 10p 10p 50p 1)"]
    for i in range(STAGES):
        ring += inverter(card, i, f"n{i}", f"n{(i + 1) % STAGES}")
    dc = ["Vdd vdd 0 5", "Vin in 0 0", *inverter(card, 1, "in", "out")]
    result = {
        "transfer": (["Vg g 0 0", "Vd d 0 5", *device], f"dc Vg {sweep} 0.05", ["V(g)", "I(Vd)"]),
        "output": ([f"Vg g 0 {gate}", "Vd d 0 0", *device], "dc Vd 0 10 0.1", ["V(d)", "I(Vd)"]),
    }
    if card != LOAD:
        result["inverter"] = dc, "dc Vin 0 5 0.02", ["V(in)", "V(out)"]
        result["ring"] = ring, "tran 10p 30n 0 20p", ["V(n0)"]
    return result


def simulate(simulator, build, folder, card, circuit, temperature, corner=None):
    """Run one circuit. Return its output table, or an error message."""
    lines, analysis, outputs = circuit
    table = folder / "out.csv"
    kind = analysis.split()[0]
    deck = ["* fitted MVSG cards"]
    if simulator == "ngspice":
        # Without method=gear, the ring of jia2021_e stops at -40 degrees C.
        deck += [f".options temp={temperature} reltol=1e-4 method=gear", ".control"]
        deck += [f"pre_osdi {build / 'mvsg.osdi'}", "set wr_singlescale", "set numdgt=10"]
        deck += [analysis, f"wrdata {table} {' '.join(outputs)}", ".endc"]
        command = ["ngspice", "-b", "deck.cir"]
    else:
        deck += [f".options device temp={temperature}"]
        deck += [".options nonlin maxstep=200 searchmethod=2"]
        # reltol=1e-4 changes the ring period by less than 1 %, and takes much longer.
        deck += [".options timeint method=gear reltol=1e-3", f".{analysis}"]
        deck += [f".print {kind} format=noindex file={table} {' '.join(outputs)}"]
        command = ["Xyce", "-plugin", str(build / "mvsg.so"), "deck.cir"]
    if corner:
        deck.append(f".lib {CARDS / simulator / 'corners.lib'} {corner}")
    else:
        deck += [f".include {CARDS / simulator / name}.lib" for name in sorted({card, LOAD})]
    deck += [*lines, ".end", ""]
    (folder / "deck.cir").write_text("\n".join(deck))
    try:
        run = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return "stopped after 300 s"
    log = run.stdout + run.stderr
    (folder / "log").write_text(log)
    if run.returncode != 0 or "aborted" in log.lower() or not table.exists():
        return f"did not finish, see {folder / 'log'}"
    rows = [line.split() for line in table.read_text().splitlines()]
    rows = np.array([[float(x) for x in row] for row in rows if row and row[0][0] in "-0123456789"])
    if not np.isfinite(rows).all():
        return "output is not finite"
    # In a DC sweep, ngspice adds the swept voltage as the first column.
    return rows[:, 1:] if simulator == "ngspice" and kind == "dc" else rows


def compare(name, spice, xyce):
    """Return (measured difference, limit, what it means)."""
    if name == "ring":
        a, b = period(spice), period(xyce)
        return abs(b / a - 1), 0.01, f"period, {a / STAGES / 2 * 1e9:.3f} ns for each stage"
    if len(spice) != len(xyce):
        raise ValueError(f"{len(spice)} DC points in ngspice, {len(xyce)} in Xyce")
    a, b = spice[:, 1], xyce[:, 1]
    if name == "inverter":
        return abs(a - b).max(), 0.01, "V, output voltage"
    on = abs(a) > 1e-6
    return abs(b[on] / a[on] - 1).max(), 0.001, "drain current above 1 uA"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi and mvsg.so")
    parser.add_argument("--out", type=Path, help="keep the netlists and results in this directory")
    parser.add_argument("--only", default="", help="run only the tests with this text in the name")
    parser.add_argument("--corners", action="store_true", help="run the corners of the v0.1 pair")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    args = parser.parse_args()
    build = args.build.resolve()
    for name in ("mvsg.osdi", "mvsg.so"):
        if not (build / name).exists():
            parser.error(f"{build / name} does not exist. Run models/mvsg/build.sh first.")
    os.environ["OMP_NUM_THREADS"] = "1"
    out = (args.out or Path(tempfile.mkdtemp(prefix="cards_"))).resolve()
    # The loads of other processes have no inverter here. validation/ tests jia2021_d.
    # run_power.py tests hemt_p, which cannot replace the switch of a 5 V inverter.
    skip = {"corners", "jia2021_d", "hemt_p"}
    cards = sorted({path.stem for path in (CARDS / "ngspice").glob("*.lib")} - skip)
    tests = [
        (card, name, circuit, temperature, corner)
        for card in (["hemt_e"] if args.corners else cards)
        for corner in (CORNERS if args.corners else (None,))
        for name, circuit in circuits(card).items()
        for temperature in TEMPERATURES
        if args.only in f"{card} {name}"
    ]
    if not tests:
        parser.error(f"no test has {args.only!r} in its name")

    def run(job):
        (card, name, circuit, temperature, corner), simulator = job
        folder = out / f"{corner or card}_{name}_{temperature}C_{simulator}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "out.csv").unlink(missing_ok=True)
        return simulate(simulator, build, folder, card, circuit, temperature, corner)

    jobs = [(test, simulator) for test in tests for simulator in ("ngspice", "xyce")]
    with ThreadPoolExecutor(args.jobs) as pool:
        tables = list(pool.map(run, jobs))

    failures = 0
    for (card, name, _, temperature, corner), spice, xyce in zip(
        tests, tables[::2], tables[1::2], strict=True
    ):
        found = [f"{s} {t}" for s, t in (("ngspice", spice), ("Xyce", xyce)) if isinstance(t, str)]
        try:
            if found:
                raise ValueError("; ".join(found))
            difference, limit, meaning = compare(name, spice, xyce)
            passed = difference <= limit
            message = f"difference {difference:.1e}, limit {limit:g} ({meaning})"
        except ValueError as error:
            passed, message = False, str(error)
        failures += not passed
        print(
            f"{'PASS' if passed else 'FAIL'}  {corner or card} {name} at {temperature} C: {message}"
        )
    print(f"{len(tests) - failures} of {len(tests)} passed. Netlists and logs: {out}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
