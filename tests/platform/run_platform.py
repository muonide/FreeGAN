#!/usr/bin/env python3
"""Test place and route.

- The technology file and the capacitance table are up to date.
- The adder, a counter, and a very small block go from Verilog to a layout with no routing errors.
  All layouts pass DRC and LVS.
- The gates of the routed adder have the function of its Verilog file.
- Simulation, only with a directory that has mvsg.osdi: the routed adder gives the delay and the
  power of results.csv.

Run it in the tool container.
"""

import argparse
import csv
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PLATFORM = REPO / "platform"
EXAMPLE = REPO / "examples" / "routed_adder"
sys.path[:0] = [str(PLATFORM), str(REPO / "tests" / "layout")]
import make_extraction_rules as rules  # noqa: E402
from run_layout_tests import expect  # noqa: E402

BLOCKS = {
    "adder8": [EXAMPLE / "adder.v"],
    "counter": [REPO / "tests" / "stdcell" / "counter.v", "--clock", "clk"],
    "constants": [REPO / "tests" / "platform" / "constants.v"],
}


def run(*command):
    """Return the output of a command, or raise an error with its last lines."""
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError((done.stdout + done.stderr)[-600:])
    return done.stdout


def check_table():
    """Solve one case again, and compare it with the table: metal2 between metal1 and metal3."""
    text = (PLATFORM / "freegan.rules").read_text(encoding="utf-8")
    table = text[text.index("Metal 2 OVER 1 UNDER 3\n") :]
    stored = [float(x) for x in re.search(r"^1\.1 (.*)$", table, re.MULTILINE)[1].split()]
    ground, coupling = rules.solve(0.125, 2, [(2, 1.1), (2, -1.1)], (1, 3))
    for new, old in ((coupling / 2, stored[0]), (ground / 2, stored[1])):
        if abs(new / old - 1) > 0.01:
            return "freegan.rules is out of date. Run make_extraction_rules.py."
    return ""


def check_block(name, folder):
    source, *options = BLOCKS[name]
    script = PLATFORM / "place_and_route.py"
    run(sys.executable, script, source, name, "--out", folder / name, *options)
    return ""


def check_function(folder):
    """Compare the routed gates with the Verilog file for all inputs. Yosys proves it."""
    library = REPO / "libs" / "stdcell" / "freegan_stdcell_tt_25C.lib"
    steps = [f"read_liberty -ignore_miss_func {library}",
             f"read_verilog {folder}/adder8/adder8.v", "rename adder8 routed",
             f"read_verilog {EXAMPLE}/adder.v", "proc",
             "miter -equiv -flatten -make_assert routed adder8 both", "hierarchy -top both",
             "flatten", "opt", "techmap",
             "sat -verify -prove-asserts -show-ports both"]  # fmt: skip
    run("yosys", "-q", "-p", "; ".join(steps))
    return ""


def check_simulation(build, folder):
    out = run(sys.executable, EXAMPLE / "simulate.py", build, "--base", folder / "adder8/adder8")
    new = dict(pair.split("=") for pair in out.split())
    with open(EXAMPLE / "results.csv", encoding="utf-8", newline="") as file:
        old = next(csv.DictReader(file))
    if new["works"] != "True":
        return "the adder gives a wrong result"
    for key in ("delay_ns", "power_mW"):
        # Another version of the router can choose other wires, so allow 10 %.
        if abs(float(new[key]) / float(old[key]) - 1) > 0.1:
            return f"{key} is {new[key]}, stored {old[key]}"
    return ""


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, nargs="?", help="directory with mvsg.osdi")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="platform_"))
    first = {
        "technology file": lambda: run(
            sys.executable, PLATFORM / "make_tech_lef.py", "--check"
        ) and "",
        "capacitance table": check_table,
        **{f"{n}: place, route, DRC, and LVS": lambda n=n: check_block(n, folder) for n in BLOCKS},
    }  # fmt: skip
    second = {"adder8: function": lambda: check_function(folder)}
    if args.build:
        second["adder8: simulation"] = lambda: check_simulation(args.build.resolve(), folder)

    def attempt(test):
        try:
            return test()
        except (RuntimeError, OSError, LookupError) as error:
            return str(error)

    results = {}
    with ThreadPoolExecutor() as pool:
        for tests in (first, second):  # The second group needs the routed adder.
            found = pool.map(attempt, tests.values())
            results |= dict(zip(tests, found, strict=True))
    for name, message in results.items():
        print(f"FAIL  {name}: {message}" if message else f"PASS  {name}")
    return 1 if expect(sum(bool(m) for m in results.values()), 0) else 0


if __name__ == "__main__":
    sys.exit(main())
