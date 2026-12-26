#!/usr/bin/env python3
"""Run MVSG in ngspice and Xyce, and compare the two simulators.

The circuits are transfer and output curves, an inverter, a 5-stage ring oscillator, and a
400 V switch, at -40, 25, and 150 degrees C. First compile the model with models/mvsg/build.sh.

All model values here are PLACEHOLDERS. They only test the software. They are not fitted.
Do not copy them into the kit.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

TEMPERATURES = (-40, 25, 150)

# PLACEHOLDER cards: L_G = 0.5 um, L_GD = 1 um, threshold voltages +1.2 V and -1.5 V.
# minc gives the inner nodes a small capacitance. ngspice transients fail without it.
# The logic cards use 1e-12 F for each meter of width.
COMMON = {
    "type": 1, "cg": 5.3e-3, "rsh": 500, "rcs": 5e-4, "rcd": 5e-4, "vx0": 1.5e5, "mu0": 0.15,
    "beta": 1.5, "ss": 0.09, "delta1": 0.01, "alpha": 4.8, "vtzeta": -0.5e-3,
    "lgs": 0.5e-6, "lgd": 1e-6, "mu0rs": 0.15, "mu0rd": 0.15, "cgrs": 5.3e-3, "cgrd": 5.3e-3,
    "delta1rs": 0, "delta1rd": 0, "ndrd": 0, "srs": 0.09, "srd": 0.09,
    "alphars": 4.8, "alphard": 4.8, "cofsm0": 3e-10, "cofdm0": 1e-10, "cofdsm0": 1e-10,
    "rth": 200, "cth": 1e-9, "minc": 1e-16,
}  # fmt: skip
E_MODE = COMMON | {
    "vto": 1.2, "igmod": 1, "flagpgan": 1, "vjg": 2.5, "ij_pgan": 9e-7, "irec_pgan": 4.5e-6,
    "irecs": 1e-9, "irecd": 1e-9,
}  # fmt: skip
CARDS = {
    "ehemt": E_MODE,
    "dhemt": COMMON | {"vto": -1.5, "minc": 1e-17},
    "switch": E_MODE | {"lgd": 15e-6, "rth": 0.5, "cth": 1e-3, "minc": 4e-11},
}


def hemt(name, drain, gate, source, card, width):
    """One transistor. {N} becomes the device prefix of the simulator."""
    return [
        f"{{N}}{name} {drain} {gate} {source} 0 dt_{name} {card} w={width} l=0.5u",
        f"Rdt_{name} dt_{name} 0 1e9",
    ]


def inverter(name, vin, vout):
    """An e-mode switch with a d-mode load (DCFL)."""
    return hemt(f"e{name}", vout, vin, "0", "ehemt", "100u") + hemt(
        f"d{name}", "vdd", vout, vout, "dhemt", "10u"
    )


def circuits():
    """Return {name: (netlist lines, analysis, outputs)}."""
    result = {}
    for card, sweep, gates in (("ehemt", "-1 6", (2, 3, 4, 5)), ("dhemt", "-5 1", (-1, 0, 1))):
        device = hemt("1", "d", "g", "0", card, "100u")
        for vds in (0.1, 5):
            lines = ["Vg g 0 0", f"Vd d 0 {vds}", *device]
            result[f"{card}_transfer_vds{vds}"] = lines, f"dc Vg {sweep} 0.05", ["V(g)", "I(Vd)"]
        for vgs in gates:
            lines = [f"Vg g 0 {vgs}", "Vd d 0 0", *device]
            result[f"{card}_output_vgs{vgs}"] = lines, "dc Vd 0 10 0.1", ["V(d)", "I(Vd)"]

    lines = ["Vdd vdd 0 5", "Vin in 0 0", *inverter("1", "in", "out")]
    result["inverter"] = lines, "dc Vin 0 5 0.02", ["V(in)", "V(out)"]

    # A short current pulse starts the ring.
    lines = ["Vdd vdd 0 PWL(0 0 1n 5)", "Istart 0 n0 PULSE(0 1m 1.1n 10p 10p 50p 1)"]
    for i in range(5):
        lines += inverter(str(i), f"n{i}", f"n{(i + 1) % 5}")
    result["ring"] = lines, "tran 5p 8n 0 10p", ["V(n0)"]

    # Two gate pulses switch 400 V and about 24 A into an inductor (double-pulse test).
    lines = [
        "Vbus bus 0 400", "Lload bus sw 100u", "Dfree sw bus ideal", "Csw sw 0 50p",
        "Rsw sw 0 1e7", ".model ideal d is=1e-9 n=1 rs=0.05 cjo=100p", "Rg drv g 5",
        "Vdrv drv 0 PWL(0 0 0.1u 0 0.11u 5 5.1u 5 5.11u 0 6u 0 6.01u 5 7u 5 7.01u 0 8u 0)",
        *hemt("1", "sw", "g", "0", "switch", "400m"),
    ]  # fmt: skip
    result["double_pulse"] = lines, "tran 1n 8u 0 5n", ["V(sw)", "I(Lload)"]
    return result


def simulate(simulator, build, folder, circuit, temperature):
    """Run one circuit. Return its output table, or an error message."""
    lines, analysis, outputs = circuit
    table = folder / "out.csv"
    kind = analysis.split()[0]
    used = {line.split()[6] for line in lines if line.startswith("{N}")}
    deck = ["* MVSG test with PLACEHOLDER parameters"]
    if simulator == "ngspice":
        module, prefix = "mvsg_cmc", "N"
        deck += [f".options temp={temperature} reltol=1e-4", ".control"]
        deck += [f"pre_osdi {build / 'mvsg.osdi'}", "set wr_singlescale", "set numdgt=10"]
        deck += [analysis, f"wrdata {table} {' '.join(outputs)}", ".endc"]
        command = ["ngspice", "-b", "deck.cir"]
    else:
        module, prefix = "mvsg_cmc_320", "Ymvsg_cmc_320 "
        # Without the line search (searchmethod=2), one inverter DC point fails at -40 degrees C.
        deck += [
            f".options device temp={temperature}",
            ".options nonlin maxstep=200 searchmethod=2",
        ]
        # The default integration method of Xyce rings on GaN ring oscillators.
        deck += [".options timeint method=gear reltol=1e-4", f".{analysis}"]
        deck += [f".print {kind} format=noindex file={table} {' '.join(outputs)}"]
        command = ["Xyce", "-plugin", str(build / "mvsg.so"), "deck.cir"]
    for name in sorted(used):
        card = " ".join(f"{key}={value}" for key, value in CARDS[name].items())
        deck.append(f".model {name} {module} {card}")
    deck += [line.replace("{N}", prefix) for line in lines]
    (folder / "deck.cir").write_text("\n".join([*deck, ".end", ""]))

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


def period(table):
    """The mean period of the last three cycles. The first cycles belong to the start."""
    time, v = table[:, 0], table[:, 1] - 1.5
    rising = np.flatnonzero((v[:-1] < 0) & (v[1:] >= 0))
    edges = time[rising] - v[rising] * np.diff(time)[rising] / np.diff(v)[rising]
    if len(edges) < 4:
        raise ValueError("the ring does not oscillate")
    return (edges[-1] - edges[-4]) / 3


def compare(name, spice, xyce):
    """Return (measured difference, limit, what it means)."""
    if name == "ring":
        return abs(period(xyce) / period(spice) - 1), 0.01, "period"
    if name == "double_pulse":
        for table in (spice, xyce):
            on = (table[:, 0] > 4.5e-6) & (table[:, 0] < 5e-6)
            off = (table[:, 0] > 5.5e-6) & (table[:, 0] < 5.9e-6)
            if table[on, 1].max() > 20 or table[off, 1].min() < 380:
                raise ValueError("the switch does not turn on and off")
        return abs(xyce[:, 2].max() / spice[:, 2].max() - 1), 0.01, "peak load current"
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
    parser.add_argument(
        "--only", default="", help="run only the circuits with this text in the name"
    )
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    args = parser.parse_args()
    build = args.build.resolve()
    for name in ("mvsg.osdi", "mvsg.so"):
        if not (build / name).exists():
            parser.error(f"{build / name} does not exist. Run models/mvsg/build.sh first.")
    os.environ["OMP_NUM_THREADS"] = "1"
    out = (args.out or Path(tempfile.mkdtemp(prefix="mvsg_"))).resolve()
    tests = [(n, c, t) for n, c in circuits().items() if args.only in n for t in TEMPERATURES]
    if not tests:
        parser.error(f"no circuit has {args.only!r} in its name")

    def run(job):
        (name, circuit, temperature), simulator = job
        folder = out / f"{name}_{temperature}C_{simulator}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "out.csv").unlink(missing_ok=True)
        return simulate(simulator, build, folder, circuit, temperature)

    jobs = [(test, simulator) for test in tests for simulator in ("ngspice", "xyce")]
    with ThreadPoolExecutor(args.jobs) as pool:
        tables = list(pool.map(run, jobs))

    failures = 0
    for (name, _, temperature), spice, xyce in zip(tests, tables[::2], tables[1::2], strict=True):
        errors = [f"{s} {t}" for s, t in (("ngspice", spice), ("Xyce", xyce)) if isinstance(t, str)]
        try:
            if errors:
                raise ValueError("; ".join(errors))
            difference, limit, meaning = compare(name, spice, xyce)
            passed = difference <= limit
            message = f"difference {difference:.1e}, limit {limit:g} ({meaning})"
        except ValueError as error:
            passed, message = False, str(error)
        failures += not passed
        print(f"{'PASS' if passed else 'FAIL'}  {name} at {temperature} C: {message}")
    print(f"{len(tests) - failures} of {len(tests)} passed. Netlists and logs: {out}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
