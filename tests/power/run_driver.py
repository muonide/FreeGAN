#!/usr/bin/env python3
"""Test the gate driver and the power stage in libs/power/.

- Layout: the stored files are up to date. The power stage passes DRC and LVS.
- Wires: the stored netlist with wires has the transistors of the schematic.
- Metal: hemt_p_wires.cir is up to date. Its two resistors give the same current as a transistor
  in 60 parts, within 2 %.
- Simulation, only with a directory that has mvsg.osdi and mvsg.so: three cases are inside the
  limits in ngspice and Xyce, and agree with results.csv. The three cases are the typical one, and
  two with extreme results.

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

REPO = Path(__file__).resolve().parents[2]
POWER = REPO / "libs" / "power"
sys.path[:0] = [str(POWER), str(REPO / "tests" / "layout")]
import metal  # noqa: E402
from run_layout_tests import drc, klayout, lvs  # noqa: E402
from simulate import Case, check, problems  # noqa: E402

LAYOUT, SCHEMATIC = POWER / "gate_driver.gds", POWER / "gate_driver.cir"
# The typical case, the slowest one, and one of those with the highest output low.
CASES = [Case(), Case("ss", 150, 0.95, 0.57), Case("sf", 150, 0.95, -0.28)]


def files(folder):
    klayout(POWER / "gate_driver.py", output=folder / LAYOUT.name)
    for path in (LAYOUT, SCHEMATIC):
        if (folder / path.name).read_bytes() != path.read_bytes():
            return f"{path.name} is out of date. Run gate_driver.py."
    return ""


def design_rules(folder):
    found = sorted(drc(LAYOUT, folder)[1])
    return f"DRC: {found}" if found else ""


def schematic(folder):
    return "" if lvs(LAYOUT, SCHEMATIC, folder, "power_stage") else "LVS does not match"


def wires():
    """Compare the transistors of the driver. Only the names of the ground can differ."""

    def transistors(path):
        text = path.read_text(encoding="utf-8").split(".subckt power_stage")[0]
        text = text.replace("vss", "gnd").replace("SUB", "sub")
        return sorted(re.findall(r"^X\S+ (.*hemt_.*)$", text, re.MULTILINE))

    same = transistors(SCHEMATIC) == transistors(POWER / "gate_driver_wires.cir")
    return "" if same else "gate_driver_wires.cir is out of date. Run extract.py."


def resistors():
    same = metal.OUTPUT.read_text(encoding="utf-8") == metal.subcircuit()
    return "" if same else "hemt_p_wires.cir is out of date. Run metal.py."


def network(build):
    wrong = [
        f"{vgs} V, {vds} V: {lumped:.1f} mA, {parts:.1f} mA in 60 parts"
        for vgs, vds, (parts, lumped, _) in metal.compare(build)
        if abs(lumped / parts - 1) > 0.02
    ]
    return "; ".join(wrong)


def simulation(simulator, build, case):
    with open(POWER / "results.csv", encoding="utf-8", newline="") as file:
        stored = next(
            row for row in csv.DictReader(file)
            if (row["corner"], int(row["temp_C"]), float(row["supply"]), float(row["vth_shift_V"]))
            == (case.corner, case.temp, case.supply, case.shift)
        )  # fmt: skip
    found = check(simulator, build, case)
    wrong = [f"{name} is outside its limit" for name in problems(found)]
    for name, value in found.items():
        # The voltages can differ by 0.1 V, the times by 0.3 ns, and everything by 5 %.
        old, absolute = float(stored[name]), 0.1 if name.endswith("_V") else 0.3
        if abs(value - old) > max(absolute, 0.05 * abs(old)):
            wrong.append(f"{name} is {value:.3f}, stored {old:.3f}")
    return "; ".join(wrong)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, nargs="?", help="directory with mvsg.osdi and mvsg.so")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"
    folder = Path(tempfile.mkdtemp(prefix="driver_"))
    tests = {
        "layout: files": lambda: files(folder),
        "layout: DRC": lambda: design_rules(folder),
        "layout: LVS": lambda: schematic(folder),
        "wires: transistors": wires,
        "metal: files": resistors,
    }
    if args.build:
        tests["metal: 60 parts"] = lambda: network(args.build)
    for case in CASES if args.build else ():
        for simulator in ("ngspice", "xyce"):
            name = f"{simulator}: {case.corner}, {case.temp} C, threshold {case.shift:+g} V"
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
