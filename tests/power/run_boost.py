#!/usr/bin/env python3
"""Test the boost converter in examples/boost/.

- Layout: the stored files are up to date. The chip passes DRC and LVS.
- Wires: the stored netlist with wires has the transistors of the schematic.
- Averaged converter: the search for the steady state uses a stable model.
- Simulation, only with a directory that has mvsg.osdi and mvsg.so: the typical case is inside the
  limits in ngspice and Xyce, and agrees with results.csv. Two extreme cases run in ngspice only.

Run it in the tool container.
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

REPO = Path(__file__).resolve().parents[2]
BOOST = REPO / "examples" / "boost"
sys.path[:0] = [str(BOOST), str(REPO / "tests" / "layout")]
from run_layout_tests import drc, klayout, lvs  # noqa: E402
from simulate import Case, averaged, check, problems  # noqa: E402

LAYOUT, SCHEMATIC = BOOST / "boost.gds", BOOST / "boost.cir"
TYPICAL = Case()
EXTREME = (Case("ff", -40, 1.05, -0.28, 1.05, 0.8), Case("ss", 150, 0.95, 0.57, 1.05, 0.8))


def files(folder):
    klayout(BOOST / "boost.py", output=folder / LAYOUT.name)
    for path in (LAYOUT, SCHEMATIC):
        if (folder / path.name).read_bytes() != path.read_bytes():
            return f"{path.name} is out of date. Run boost.py."
    return ""


def design_rules(folder):
    found = sorted(drc(LAYOUT, folder)[1])
    return f"DRC: {found}" if found else ""


def schematic(folder):
    return "" if lvs(LAYOUT, SCHEMATIC, folder, "boost_chip") else "LVS does not match"


def wires():
    """Compare the sizes of the transistors. Only the names of inner nets can differ."""

    def transistors(path, name):
        text = path.read_text(encoding="utf-8")
        text = re.search(rf"^\.subckt {name} .*?^\.ends", text, re.M | re.S | re.I).group()
        return sorted(re.findall(r"^X.*(hemt_.*)$", text, re.M))

    same = transistors(SCHEMATIC, "control") == transistors(BOOST / "control_wires.cir", "control")
    return "" if same else "control_wires.cir is out of date. Run extract.py."


def stable():
    matrix, (current, voltage) = averaged(TYPICAL)
    if (np.linalg.eigvals(matrix).real >= 0).any() or current <= 0:
        return "the averaged converter is not stable"
    # Two times the input, minus the losses
    return "" if 44 < voltage < 48 else f"the averaged converter gives {voltage:.1f} V"


def simulation(simulator, build, case):
    with open(BOOST / "results.csv", encoding="utf-8", newline="") as file:
        stored = next(row for row in csv.DictReader(file) if same_case(row, case))
    found = check(simulator, build, case)
    wrong = [f"{name} is outside its limit" for name in problems(found)]
    for name, value in found.items():
        # The spike lasts for some ns, so its height depends on the time steps.
        relative = 0.15 if name == "drain_spike_mA" else 0.05
        old, absolute = float(stored[name]), 0.1 if name.endswith("_V") else 0.5
        if abs(value - old) > max(absolute, relative * abs(old)):
            wrong.append(f"{name} is {value:.3f}, stored {old:.3f}")
    return "; ".join(wrong)


def same_case(row, case):
    return all(
        row[name] == value if isinstance(value, str) else float(row[name]) == value
        for name, value in vars(case).items()
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, nargs="?", help="directory with mvsg.osdi and mvsg.so")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"
    folder = Path(tempfile.mkdtemp(prefix="boost_"))
    tests = {
        "layout: files": lambda: files(folder),
        "layout: DRC": lambda: design_rules(folder),
        "layout: LVS": lambda: schematic(folder),
        "wires: transistors": wires,
        "averaged converter": stable,
    }
    if args.build:
        runs = [("xyce", TYPICAL), ("ngspice", TYPICAL), *(("ngspice", c) for c in EXTREME)]
        for simulator, case in runs:
            name = f"{simulator}: {case.corner}, {case.temp_C} C, input {case.vin:g} x 24 V"
            tests[name] = lambda s=simulator, c=case: simulation(s, args.build, c)

    def run(test):
        try:
            return test()
        except (RuntimeError, OSError, subprocess.SubprocessError) as error:
            return str(error)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = dict(zip(tests, pool.map(run, tests.values()), strict=True))
    for name, message in results.items():
        print(f"FAIL  {name}: {message}" if message else f"PASS  {name}")
    return 1 if any(results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
