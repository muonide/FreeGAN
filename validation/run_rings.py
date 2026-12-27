#!/usr/bin/env python3
"""Test B: predict the ring oscillators and the inverter of yuan2022thesis.

The script simulates the ring oscillator in examples/ring_oscillator/ with the wires that
tech/pex/ found, and the inverter without wires. It writes two files next to this script:

- predicted_rings.csv: the delay of one stage against the supply voltage and the temperature
- predicted_inverter.csv: the transfer curve at 5 V and 25 C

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

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "tests" / "models"))
from run_mvsg import period  # noqa: E402

STAGES = 7
SUPPLIES = (4, 4.5, 5, 5.5, 6)
TEMPERATURES = (-40, 25, 50, 75, 100, 125, 150)
CORNERS = ("tt", "ff", "ss", "fs", "sf")
FRINGE = "1e-10"  # F/m, the value in the cards. No public source gives it.


def cards(corner, fringe=FRINGE):
    """Return the cards of one corner, with another fringing capacitance if wanted."""
    text = (REPO / "models/cards/ngspice/corners.lib").read_text(encoding="utf-8")
    section = re.search(rf"^\.lib {corner}\n(.*?)^\.endl", text, flags=re.MULTILINE | re.DOTALL)
    section, count = re.subn(r"(cof\w+0)=1e-10\b", rf"\1={fringe}", section[1])
    assert count == 6
    return section


def simulate(osdi, lines, analysis, output, temp):
    """Run ngspice and return the output table."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        deck = ["* prediction", *lines, f".options temp={temp} reltol=1e-4 method=gear", ".control"]
        deck += [f"pre_osdi {osdi}", "set wr_singlescale", "set numdgt=10", analysis]
        deck += [f"wrdata out.txt {output}", ".endc", ".end", ""]
        (folder / "deck.cir").write_text("\n".join(deck))
        subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, timeout=120)
        return np.loadtxt(folder / "out.txt")


def ring_delay(osdi, circuit, corner, vdd, temp, fringe=FRINGE):
    """Return the delay of one stage in nanoseconds."""
    pins = re.search(r"^\.SUBCKT ring_oscillator (.*)$", circuit, flags=re.MULTILINE)[1].split()
    nodes = " ".join("0" if pin in ("SUB", "gnd") else pin for pin in pins)
    lines = [cards(corner, fringe), circuit, f"X1 {nodes} ring_oscillator"]
    lines += [f"Vdd vdd 0 PWL(0 0 1n {vdd})", "Istart 0 n0 PULSE(0 1m 1.1n 10p 10p 50p 1)"]
    end = 60 if temp > 100 or corner[0] == "s" else 30
    rows = simulate(osdi, lines, f"tran 10p {end}n 0 20p", "v(n0)", temp)
    return period(rows) / STAGES / 2 * 1e9


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    folder = REPO / "examples" / "ring_oscillator"
    circuits = {
        wires: (folder / f"ring_{wires}.cir").read_text(encoding="utf-8")
        for wires in ("typical", "thin_oxide", "thick_oxide")
    }
    circuits["none"] = re.sub(r"^C\d+ .*\n", "", circuits["typical"], flags=re.MULTILINE)

    conditions = {(vdd, 25) for vdd in SUPPLIES} | {(5, temp) for temp in TEMPERATURES}
    jobs = [(corner, "typical", FRINGE, *c) for corner in CORNERS for c in sorted(conditions)]
    for wires in ("none", "thin_oxide", "thick_oxide"):
        jobs.append(("tt", wires, FRINGE, 5, 25))
    for fringe in ("2e-10", "3e-10"):
        jobs += [("tt", "typical", fringe, *c) for c in sorted(conditions)]

    def run(job):
        corner, wires, fringe, vdd, temp = job
        return ring_delay(osdi, circuits[wires], corner, vdd, temp, fringe)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        delays = list(pool.map(run, jobs))
    with open(args.out / "predicted_rings.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["corner", "wires", "fringe_F_per_m", "vdd_V", "temp_C", "delay_ns"])
        writer.writerows([*job, f"{delay:.4f}"] for job, delay in zip(jobs, delays, strict=True))

    curves = []
    for corner in CORNERS:
        lines = [cards(corner), "Vdd vdd 0 5", "Vin in 0 0", "Xe out in 0 0 hemt_e w=36u"]
        lines += ["Xd vdd out out 0 hemt_d w=12u"]
        curves.append(simulate(osdi, lines, "dc Vin 0 5 0.05", "v(out)", 25)[:, 1])
    with open(args.out / "predicted_inverter.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["vin_V", *(f"vout_{corner}_V" for corner in CORNERS)])
        for i, row in enumerate(np.array(curves).T):
            writer.writerow([f"{i * 0.05:.2f}", *(f"{v:.4f}" for v in row)])
    for job, delay in zip(jobs, delays, strict=True):
        print(*job, f"{delay:.3f} ns")


if __name__ == "__main__":
    main()
