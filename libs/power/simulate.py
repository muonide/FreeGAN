#!/usr/bin/env python3
"""Check the gate driver against its limits, in all corners and from -40 °C to 150 °C.

The driver switches the 100 V transistor of the power stage in a double-pulse test: the first pulse
charges an inductor, and the second pulse switches the transistor on while the current flows. A
second test raises the drain by 50 V in 1 ns while the driver holds the transistor off.

The driver has the wire capacitances of its layout, and its supply and ground lines have the
inductance of a package. Without --only, the script writes results.csv.

Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import itertools
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CARDS = HERE.parents[1] / "models" / "cards"
WIRES = HERE / "gate_driver_wires.cir"

BUS = 50.0  # V
CURRENT = 0.05  # A, at the end of the first pulse
VDD, VDR = 5.0, 6.5  # V, the supplies of the logic and of the driver
TOLERANCE = 0.05  # of both supplies
INDUCTANCE = 1.0  # nH, in each supply line and in the ground line
STOP = 700  # ns
OFF_EDGE = 600  # ns, when the drain rises by 50 V in the second test

# {result: (lowest, highest)}
LIMITS = {
    "gate_max_V": (None, 7.0),  # Highest gate voltage of the power transistor
    "gate_min_V": (-4.0, None),  # Lowest gate voltage of the power transistor
    "logic_gate_max_V": (None, 6.0),  # Highest gate voltage of the e-mode switches in the driver
    "logic_gate_min_V": (-4.0, None),
    "out_low_V": (None, 1.0),
    "out_high_drop_V": (None, 0.05),  # Driver supply minus output high
    "bump_V": (None, 2.5),  # Highest gate voltage while the drain rises by 50 V in 1 ns
    "drain_on_V": (None, 1.5),  # Drain voltage at the end of the second pulse
    "delay_on_ns": (0, 40.0),  # From the input to half of the drain voltage
    "delay_off_ns": (0, 15.0),
}


@dataclass(frozen=True)
class Case:
    """One set of conditions."""

    corner: str = "tt"
    temp: int = 25
    supply: float = 1.0  # Factor of both supplies
    shift: float = 0.0  # Shift of the threshold voltage of the power transistor, in V


def all_cases():
    """Return the typical case and the extreme cases.

    The shift of -0.28 V is the spread of the logic transistors. With +0.57 V, the threshold
    voltage of the power transistor is 2.9 V, the highest value in imec2025brochure.
    """
    cases = [Case()]
    for corner, temp, (supply, shift) in itertools.product(
        ("tt", "ff", "ss", "fs", "sf"),
        (-40, 25, 150),
        itertools.product((1 - TOLERANCE, 1 + TOLERANCE), (-0.28, 0.57)),
    ):
        cases.append(Case(corner, temp, supply, shift))
    return cases


def pwl(points):
    return "PWL(" + " ".join(f"{time}n {value:g}" for time, value in points) + ")"


def pulse_test(case, driver, vdr=VDR, current=CURRENT):
    """Return the lines of the double-pulse test. driver holds the subcircuit gate_driver."""
    high = VDD * case.supply
    points = [(0, 0)]
    for start, stop in ((100, 300), (400, 500)):
        points += [(start, 0), (start + 1, high), (stop, high), (stop + 1, 0)]
    return [
        *stage(case, driver, vdr),
        f"Vin in 0 {pwl([*points, (STOP, 0)])}",
        f"Vbus bus 0 {BUS}",
        f"Lload bus drain {BUS * 200e-9 / current:g}",
        ".model diode d is=1e-12 n=1 rs=0.3 cjo=1p",
        "Dload drain bus diode",
    ]


def hold_test(case, driver, vdr=VDR):
    """Return the lines of the test with the fast drain voltage."""
    edge = [(0, 0), (OFF_EDGE, 0), (OFF_EDGE + 1, BUS), (STOP, BUS)]
    return [*stage(case, driver, vdr), "Vin in 0 0", f"Vbus drain 0 {pwl(edge)}"]


def stage(case, driver, vdr):
    """Return the power stage. ngspice reads the name gnd as node 0, so the ground is vss."""
    return [
        f".lib {CARDS}/NAME/corners.lib {case.corner}",
        f".include {CARDS}/NAME/hemt_p.lib",
        f".include {HERE}/hemt_p_wires.cir",
        driver,
        f"Vvdd vdd0 0 {VDD * case.supply:g}",
        f"Vvdr vdr0 0 {vdr * case.supply:g}",
        f"Lvdd vdd0 vdd {INDUCTANCE}n",
        f"Lvdr vdr0 vdr {INDUCTANCE}n",
        f"Lvss vss 0 {INDUCTANCE}n",
        "Xdriver in out vdd vdr vss 0 gate_driver",
        f"Vshift out gate {case.shift:g}",
        "Vsense drain d 0",
        "Xpower d gate vss 0 hemt_p_wires",
    ]


OUTPUTS = "V(in) V(Xdriver{0}n1) V(out) V(drain) V(vss) V(vdr) I(Vvdd) I(Vvdr) I(Vsense)"


def run(simulator, build, lines, case):
    """Simulate, and return the columns: time in ns, then OUTPUTS."""
    build = build.resolve()
    # MVSG sometimes stops ngspice at an edge. Other steps then help, as for the standard cells.
    for step, reltol in ((0.25, 3e-4), (0.15, 2e-4), (0.1, 1e-3), (0.2, 1e-4)):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder, "out.txt")
            tran = f"tran 0.1n {STOP}n 0 {step}n"
            deck = ["* gate driver", *(line.replace("NAME", simulator) for line in lines)]
            if simulator == "ngspice":
                deck += [f".options temp={case.temp} method=gear reltol={reltol} abstol=1e-9"]
                deck += [".options vntol=1e-5 chgtol=1e-15 gmin=1e-11", ".control"]
                deck += ["set wr_singlescale", f"pre_osdi {build / 'mvsg.osdi'}", tran]
                deck += [f"wrdata {table} {OUTPUTS.format('.')}", ".endc"]
                command = ["ngspice", "-b", "deck.cir"]
            else:
                deck += [f".options device temp={case.temp}", f".{tran}"]
                deck += [f".options timeint method=gear reltol={reltol}"]
                deck += [".options nonlin maxstep=200 searchmethod=2"]
                deck += [f".print tran format=noindex file={table} {OUTPUTS.format(':')}"]
                command = ["Xyce", "-plugin", str(build / "mvsg.so"), "deck.cir"]
            Path(folder, "deck.cir").write_text("\n".join([*deck, ".end", ""]), encoding="utf-8")
            try:
                log = subprocess.run(
                    command, cwd=folder, capture_output=True, text=True, timeout=120
                )
            except subprocess.TimeoutExpired:
                continue
            text = table.read_text(encoding="utf-8") if table.exists() else ""
        rows = [row.split() for row in text.splitlines()]
        rows = np.array([[float(x) for x in r] for r in rows if r and r[0][0] in "-0123456789"])
        if len(rows) and np.isfinite(rows).all() and rows[-1, 0] > 0.999e-9 * STOP:
            rows[:, 0] *= 1e9
            return rows.T
    raise RuntimeError(f"{simulator} did not finish {case}:\n{log.stdout[-1500:]}{log.stderr}")


def crossing(time, voltage, level, start):
    """Return the time from start until the voltage crosses the level, or infinity."""
    above = voltage > level
    index = np.nonzero((above[1:] != above[:-1]) & (time[1:] > start))[0]
    if not len(index):
        return np.inf
    i = index[0]
    part = (level - voltage[i]) / (voltage[i + 1] - voltage[i])
    return time[i] + part * (time[i + 1] - time[i]) - start


def measure(pulse, hold=None):
    """Return the results of one case as {name: value}."""
    time, inside, n1, out, drain, vss, vdr, i_vdd, i_vdr, _ = pulse

    def at(values, moment):
        return float(np.interp(moment, time, values))

    def power(moment):
        # A supply gives current, so SPICE counts it as negative.
        return -1e3 * sum(at(v, moment) * at(i, moment) for v, i in ((vdr, i_vdr), (vdd, i_vdd)))

    vdd = np.full_like(time, inside.max())
    gate, logic = out - vss, np.concatenate([inside - vss, n1 - vss])

    def between(start, low, high):
        first, last = (crossing(time, drain, BUS * level, start) for level in (low, high))
        return last - first

    found = {
        "gate_max_V": gate.max(),
        "gate_min_V": gate.min(),
        "logic_gate_max_V": logic.max(),
        "logic_gate_min_V": logic.min(),
        "out_low_V": at(gate, 395),
        "out_high_drop_V": at(vdr - out, 495),
        "drain_on_V": at(drain - vss, 495),
        "delay_on_ns": crossing(time, drain, BUS / 2, 400.5),
        "delay_off_ns": crossing(time, drain, BUS / 2, 500.5),
        "fall_ns": between(400.5, 0.9, 0.1),
        "rise_ns": between(500.5, 0.1, 0.9),
        "power_off_mW": power(395),
        "power_on_mW": power(495),
    }
    if hold is not None:
        found["bump_V"] = (hold[3] - hold[5])[hold[0] > OFF_EDGE - 1].max()
    return {name: float(value) for name, value in found.items()}


def problems(found):
    """Return the names of the results outside their limits."""
    return [
        name
        for name, (low, high) in LIMITS.items()
        if name in found
        and not (-np.inf if low is None else low) <= found[name] <= (high or np.inf)
    ]


def check(simulator, build, case, driver=None):
    """Run both tests of one case, and return the results."""
    driver = driver or f".include {WIRES}"
    tests = (pulse_test(case, driver), hold_test(case, driver))
    return measure(*(run(simulator, build, lines, case) for lines in tests))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi and mvsg.so")
    parser.add_argument("--only", choices=("typical",), help="run one case, and write no file")
    parser.add_argument("--simulator", choices=("ngspice", "xyce"), default="ngspice")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"
    cases = [Case()] if args.only else all_cases()

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda case: check(args.simulator, args.build, case), cases))

    rows, failures = [], 0
    for case, found in zip(cases, results, strict=True):
        wrong = problems(found)
        failures += bool(wrong)
        rows.append({
            "corner": case.corner, "temp_C": case.temp, "supply": f"{case.supply:g}",
            "vth_shift_V": case.shift, **{name: f"{value:.3f}" for name, value in found.items()},
        })  # fmt: skip
        if wrong:
            print(f"FAIL  {case}: {', '.join(f'{n} = {found[n]:.2f}' for n in wrong)}")
    if args.only:
        for name, value in results[0].items():
            print(f"{name:18} {value:8.2f}")
    else:
        for name in results[0]:
            values = [found[name] for found in results]
            print(f"{name:18} {values[0]:8.2f}   {min(values):8.2f} to {max(values):8.2f}")
        if args.simulator == "ngspice":
            with open(HERE / "results.csv", "w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    print(f"{len(cases) - failures} of {len(cases)} cases are inside the limits")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
