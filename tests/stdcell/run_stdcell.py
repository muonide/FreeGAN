#!/usr/bin/env python3
"""Test the standard cells and the 8-bit adder.

- Layout: the stored files are up to date. Each cell and the adder pass DRC and LVS.
- Wires: the stored netlists with wires have the transistors of the layout.
- Timing files: Yosys maps a counter to the cells, and OpenSTA finds the delay of the adder.
- Simulation, only with a directory that has mvsg.osdi: the noise margins agree with
  noise_margins.csv, and the adder gives the results of results.csv in the typical case.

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
CELLS = REPO / "libs" / "stdcell"
ADDER = REPO / "examples" / "adder"
sys.path[:0] = [str(CELLS), str(REPO / "tests" / "layout")]
import cells  # noqa: E402
from characterize import LIBRARIES  # noqa: E402
from run_layout_tests import drc, expect, klayout, lvs  # noqa: E402

STORED = {"full_adder": ADDER / "full_adder_wires.cir"}
STORED |= {c.name: REPO / "validation" / f"{c.name}_wires.cir" for c in cells.PUBLISHED}
STORED |= {c.name: CELLS / "freegan_stdcell_wires.cir" for c in cells.CELLS}


def transistors(path, name):
    """Return the sizes of the transistors of one cell, without the names of the nets."""
    text = path.read_text(encoding="utf-8")
    body = re.search(rf"^\.SUBCKT {name} .*?^\.ENDS", text, re.MULTILINE | re.DOTALL)[0]
    return sorted(re.findall(r"^X.* (hemt_.*)$", body, re.MULTILINE))


def check_cell(name, folder):
    layout = folder / f"{name}.gds"
    errors = drc(layout, folder)[1]
    if errors:
        return f"DRC: {sorted(errors)}"
    if not lvs(layout, layout.with_suffix(".cir"), folder, name):
        return "LVS does not match"
    if name not in STORED:
        return ""
    new = transistors(folder / f"{name}_extracted.cir", name)
    same = new == transistors(STORED[name], name)
    return "" if same else f"{STORED[name].name} is out of date. Run extract.py."


def check_files(script, stored, folder):
    klayout(script, output=folder / stored.name)
    for path in (stored, *(stored.with_suffix(x) for x in (".cir", ".lef"))):
        if not path.exists():  # The adder has no LEF file.
            continue
        if (folder / path.name).read_bytes() != path.read_bytes():
            return f"{path.name} is out of date. Run {script.name}."
    return ""


def close(new, old):
    """Compare two rows of a table. Allow 3 % or 0.02."""
    for key, value in old.items():
        try:
            wrong = abs(float(new[key]) - float(value)) > max(0.02, 0.03 * abs(float(value)))
        except ValueError:
            wrong = str(new[key]) != value
        if wrong:
            return f"{key} is {new[key]}, stored {value}"
    return ""


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def check_noise(build, folder):
    script = CELLS / "characterize.py"
    command = [sys.executable, script, build, "--only", "noise", "--out", folder]
    subprocess.run(command, check=True, capture_output=True)
    pairs = zip(read(folder / "noise_margins.csv"), read(CELLS / "noise_margins.csv"), strict=True)
    return next(filter(None, (close(new, old) for new, old in pairs)), "")


def check_adder(build):
    command = [sys.executable, ADDER / "simulate.py", build, "--first"]
    out = subprocess.run(command, check=True, capture_output=True, text=True).stdout
    return close(dict(pair.split("=") for pair in out.split()), read(ADDER / "results.csv")[0])


def check_timing(library):
    """Use one timing file in Yosys and OpenSTA."""
    lib = CELLS / f"freegan_stdcell_{library}.lib"
    source = REPO / "tests" / "stdcell" / "counter.v"
    steps = [f"read_liberty -lib {lib}", f"read_verilog {source}", "synth -top counter"]
    steps += [f"dfflibmap -liberty {lib}", f"abc -liberty {lib}", "opt_clean", "check -assert"]
    steps += ["select -assert-count 4 t:dff_x1", "select -assert-none t:$*"]
    subprocess.run(["yosys", "-q", "-p", "; ".join(steps)], check=True, capture_output=True)
    command = [sys.executable, ADDER / "timing.py", "--library", library]
    out = subprocess.run(command, check=True, capture_output=True, text=True).stdout
    found = re.findall(r"^(?:co|s\[7\]) \(output\) +\S+ +([\d.]+)", out, re.MULTILINE)
    if len(found) != 2:
        return "OpenSTA does not find both paths"
    corner, temp = LIBRARIES[library]
    simulated = next(
        float(r["delay_ns"])
        for r in read(ADDER / "results.csv")
        if (r["corner"], int(r["temp_C"])) == (corner, temp)
    )
    ratio = max(map(float, found)) / simulated
    # The input capacitance covers a complete edge, so OpenSTA must be slower, but not by half.
    return "" if 1.0 < ratio < 1.5 else f"OpenSTA gives {ratio:.2f} times the simulated delay"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, nargs="?", help="directory with mvsg.osdi")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="stdcell_"))
    klayout(CELLS / "draw_cells.py", output=folder / "all.gds", folder=folder)
    names = [cell.name for cell in (*cells.CELLS, *cells.PUBLISHED, cells.FULL_ADDER)]
    tests = {f"{name}: DRC, LVS, and wires": lambda n=name: check_cell(n, folder) for name in names}
    layouts = CELLS / "freegan_stdcell.gds"
    tests["cells: files"] = lambda: check_files(CELLS / "draw_cells.py", layouts, folder)
    top = ADDER / "adder.gds"

    def adder():
        problem = check_files(ADDER / "adder.py", top, folder)
        return problem or check_cell("adder", folder)

    tests["adder: files, DRC, and LVS"] = adder
    for library in LIBRARIES:
        tests[f"timing file {library}"] = lambda name=library: check_timing(name)
    if args.build:
        build = args.build.resolve()
        tests["cells: noise margins"] = lambda: check_noise(build, folder)
        tests["adder: simulation"] = lambda: check_adder(build)

    def run(test):
        try:
            return test()
        except (RuntimeError, OSError, subprocess.SubprocessError) as error:
            return str(error)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = dict(zip(tests, pool.map(run, tests.values()), strict=True))
    for name, message in results.items():
        print(f"FAIL  {name}: {message}" if message else f"PASS  {name}")
    unused = expect(sum(bool(m) for m in results.values()), 0)
    return 1 if unused else 0


if __name__ == "__main__":
    sys.exit(main())
