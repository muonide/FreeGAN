#!/usr/bin/env python3
"""Simulate the start of the boost converter, and what happens when it is used wrongly.

These simulations have up to 2300 periods. So they leave out the control logic, the wires, and the
inductances of the pins. The power transistor, the gate driver, and all parts beside the chip stay.
The last case, "clock", has only a few periods, so it has the complete chip.

The script uses Xyce, because ngspice stops at one of the many edges. It writes startup.csv. The two
long cases take about 40 minutes. Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from simulate import (
    CARDS,
    HERE,
    LOAD,
    PERIOD,
    REPO,
    VDD,
    VDR,
    VIN,
    Case,
    chip,
    power_path,
    run,
    start_from,
)

NAMES = ("gate", "drain", "vout", "i_coil", "i_drain")
OUTPUTS = "V(gate) V(drain) V(vout) I(Vcoil) I(Vdrain)"
PULSE = f"PULSE(0 {VDD} {{start}}n 5n 5n {PERIOD / 2 - 5}n {PERIOD}n)"

# {case: (what happens, start of the switching in us, input voltage, load in ohm, time in us)}
CASES = {
    "ramp": ("Input rises in 2 ms", 0, f"PWL(0 0 2m {VIN})", LOAD, 2300),
    "fast ramp": ("Input rises in 0.2 ms", 0, f"PWL(0 0 0.2m {VIN})", LOAD, 500),
    "step": ("Input rises in 1 us", 0, f"PWL(0 0 1u {VIN})", LOAD, 200),
    "late": ("Switching starts after the input", 5, f"{VIN}", LOAD, 200),
    "no load": ("The load is lost at 47 V", 0, f"{VIN}", 1e7, 2300),
    "clock": ("The clock stops while the switch is on", 0, f"{VIN}", LOAD, 10),
}


def simulate(build, name):
    """Return the waves of one case."""
    _, start, vin, load, stop = CASES[name]
    case = Case()
    if name == "clock":
        # One edge turns the switch on, and then the clock stays high.
        lines = [*chip(case, f"PWL(0 0 100n 0 102n {VDD})"), *power_path(case, load, vin)]
        lines += start_from(0.027, 47.3, case)
    else:
        lines = [
            f".lib {CARDS}/NAME/corners.lib tt",
            f".include {CARDS}/NAME/hemt_p.lib",
            f".include {REPO}/libs/power/gate_driver_wires.cir",
            f".include {REPO}/libs/power/hemt_p_wires.cir",
            f"Vvdd vdd 0 {VDD}",
            f"Vvdr vdr 0 {VDR}",
            f"Vpwm pwm 0 {PULSE.format(start=start * 1000 + 100)}",
            "Xdriver pwm gate vdd vdr 0 0 gate_driver",
            "Xpower d gate 0 0 hemt_p_wires",
            "Vdrain drain d 0",
            "Rdrain switch drain 1m",
            *(line for line in power_path(case, load, vin) if not line.startswith("Lloop")),
            "Rloop loop vout 1m",
        ]
        if name == "no load":
            lines.append(".ic V(vout)=47.3")
    return run("xyce", build, lines, 25, stop * 1000, NAMES, OUTPUTS, step=50.0, timeout=7200)


def measure(waves):
    """Return the results of one case as {name: value}."""
    time, vout, gate = waves["time"], waves["vout"], waves["gate"]
    on = gate > VDR - 0.5
    above = np.nonzero(waves["drain"] > 80)[0]
    last = time > time[-1] - PERIOD
    return {
        "coil_peak_mA": 1e3 * waves["i_coil"][on].max(),
        "vout_max_V": vout.max(),
        "vout_end_V": np.trapezoid(vout[last], time[last]) / np.ptp(time[last]),
        "drain_max_V": waves["drain"].max(),
        "drain_on_V": waves["drain"][on & (waves["i_drain"] > 0.02)].max(),
        "gate_max_V": gate.max(),
        "above_80V_us": time[above[0]] / 1000 if len(above) else np.nan,
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.so")
    parser.add_argument("--only", choices=CASES, help="run one case, and write no file")
    parser.add_argument("--waves", type=Path, help="directory for the waves, as NumPy files")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"

    def one(name):
        waves = simulate(args.build, name)
        if args.waves:
            args.waves.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(args.waves / f"{name.replace(' ', '_')}.npz", **waves)
        return measure(waves)

    names = [args.only] if args.only else list(CASES)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = dict(zip(names, pool.map(one, names), strict=True))
    for name, found in results.items():
        print(f"{name}: {CASES[name][0]}")
        for key, value in found.items():
            print(f"    {key:14} {value:8.2f}")
    if not args.only:
        with open(HERE / "startup.csv", "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["case", "event", *results[names[0]]])
            for name, found in results.items():
                writer.writerow([name, CASES[name][0], *(f"{v:.2f}" for v in found.values())])


if __name__ == "__main__":
    sys.exit(main())
