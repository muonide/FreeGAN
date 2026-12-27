#!/usr/bin/env python3
"""Test D: predict the inverters of yuan2022thesis, Fig. 4-2, at high temperature.

The script simulates an inverter with a d-mode load (ED) and one with an e-mode load (EE) on a
grid of supply voltages and temperatures. It writes two files next to this script:

- predicted_temperature.csv: the levels, the switching point, the gain, and the noise margins
- predicted_temperature_curves.csv: the transfer curves at 5 V

Run it in the tool container, after models/mvsg/build.sh. temperature.md has the rules.
"""

import argparse
import csv
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from run_inverters import measure

HERE = Path(__file__).resolve().parent
CARDS = HERE.parent / "models" / "cards" / "ngspice"
SUPPLIES = (2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6)
TEMPERATURES = (25, 100, 150, 200, 250, 300, 400, 500)
LOADS = {  # The switch is 36 um wide, and the load is 12 um wide.
    "ED": "Xl vdd out out 0 hemt_d w=12u",  # gate tied to the source
    "EE": "Xl vdd vdd out 0 hemt_e w=12u",  # gate tied to the drain
}
QUANTITIES = ("voh_V", "vol_V", "vm_V", "gain", "nml_V", "nmh_V")


def simulate(osdi, cards, load, temp):
    """Return {supply: (input, output)}. One ngspice run does all supplies."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        lines = ["* inverter"]
        lines += [(cards / f"hemt_{x}.lib").read_text(encoding="utf-8") for x in "ed"]
        lines += ["Vdd vdd 0 5", "Vin in 0 0", "Xs out in 0 0 hemt_e w=36u", LOADS[load]]
        lines += [f".options temp={temp} reltol=1e-5", ".control", f"pre_osdi {osdi}"]
        lines += ["set wr_singlescale", "set numdgt=10"]
        for vdd in SUPPLIES:
            lines += [f"alter Vdd dc = {vdd}", f"dc Vin 0 {vdd} 0.02", f"wrdata {vdd}.txt v(out)"]
        lines += [".endc", ".end", ""]
        (folder / "deck.cir").write_text("\n".join(lines))
        subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, timeout=120)
        result = {}
        for vdd in SUPPLIES:
            rows = np.loadtxt(folder / f"{vdd}.txt", ndmin=2)
            if rows[-1, 0] < vdd - 0.03:
                raise ValueError(f"{load}, {vdd} V, {temp} C: the sweep did not finish")
            result[vdd] = rows[:, 0], rows[:, 1]
    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--round1", type=Path, help="directory with the two cards of round 1")
    parser.add_argument("--name", default="round2", help="name of the present cards in the files")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    sets = {args.name: CARDS} | ({"round1": args.round1} if args.round1 else {})
    jobs = [(s, load, temp) for s in sets for load in LOADS for temp in TEMPERATURES]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        found = pool.map(lambda j: simulate(osdi, sets[j[0]], *j[1:]), jobs)
        found = dict(zip(jobs, found, strict=True))
    levels, curves = [], []
    for (cards, load, temp), sweeps in found.items():
        for vdd, (vin, vout) in sweeps.items():
            try:
                values = measure(vin, vout)
            except (ValueError, IndexError):  # not a working inverter
                values = {"voh_V": vout[0], "vol_V": vout[-1]}
            row = [f"{values[q]:.4f}" if q in values else "" for q in QUANTITIES]
            levels.append([cards, load, vdd, temp, *row])
            if vdd == 5:
                curves += [
                    [cards, load, temp, f"{x:.2f}", f"{y:.4f}"]
                    for x, y in zip(vin[::5], vout[::5], strict=True)
                ]
    for name, head, rows in (
        ("predicted_temperature.csv", ["cards", "load", "vdd_V", "temp_C", *QUANTITIES], levels),
        (
            "predicted_temperature_curves.csv",
            ["cards", "load", "temp_C", "vin_V", "vout_V"],
            curves,
        ),
    ):
        with open(args.out / name, "w", encoding="utf-8", newline="") as file:
            csv.writer(file, lineterminator="\n").writerows([head, *rows])
    for row in levels:
        if row[2] == 5:
            print(*row)


if __name__ == "__main__":
    main()
