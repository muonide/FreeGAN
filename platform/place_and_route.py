#!/usr/bin/env python3
"""Make a layout from Verilog, and check it.

    platform/place_and_route.py examples/routed_adder/adder.v adder8

The steps are synthesis (Yosys), place and route (OpenROAD), the layout of the block (KLayout), and
the DRC and LVS decks. The results go to build/<block>/:

- <block>.gds: the layout
- <block>.cir: the netlist for LVS and for a simulation
- <block>.spef: the resistance and the capacitance of the wires
- <block>.txt: the area, the timing, the power, and the voltage drop

Run it in the tool container, from the top of the repository.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CELLS = REPO / "libs" / "stdcell"


def run(command, log):
    """Run one tool, and return its output. Stop if it fails."""
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    text = done.stdout + done.stderr
    log.write_text(text, encoding="utf-8")
    if done.returncode or re.search(r"^(\[ERROR|ERROR:)", text, re.MULTILINE):
        hint = " Try a lower --utilization." if "DPL-" in text[-1500:] else ""
        raise SystemExit(f"{command[0]} failed.{hint} {log} has the details:\n{text[-1500:]}")
    return text


def synthesize(args, library, out):
    """Map the Verilog to the cells of the library."""
    netlist = out / f"{args.top}_mapped.v"
    sources = " ".join(str(path) for path in args.verilog)
    steps = [
        f"read_liberty -lib {library}",
        f"read_verilog {sources}",
        f"synth -flatten -top {args.top}",
        f"dfflibmap -liberty {library}",
        f"abc -liberty {library}",
        "hilomap -hicell tieh_x1 y -locell tiel_x1 y",
        "opt_clean -purge",
        "check -assert",
        "select -assert-none t:$*",
        f"stat -liberty {library}",
        f"write_verilog -noattr {netlist}",
    ]
    run(["yosys", "-p", "; ".join(steps)], out / "yosys.log")
    return netlist


def place_and_route(args, library, netlist, out):
    values = {
        "platform": HERE, "cells": CELLS, "library": library, "netlist": netlist, "top": args.top,
        "out": out, "utilization": args.utilization, "clock": args.clock, "period": args.period,
    }  # fmt: skip
    script = out / "openroad.tcl"
    lines = [f"set {name} {{{value}}}" for name, value in values.items()]
    lines.append(f"source {HERE}/flow.tcl")
    script.write_text("\n".join(lines) + "\n", encoding="utf-8")
    text = run(["openroad", "-exit", "-no_splash", script], out / "openroad.log")
    report = text[text.index("== area") :]
    (out / f"{args.top}.txt").write_text(report, encoding="utf-8")
    if (out / f"{args.top}.route_errors").read_text(encoding="utf-8").strip():
        raise SystemExit(f"The router left errors. {out}/{args.top}.route_errors has them.")
    return report


def klayout(script, log, **variables):
    command = ["klayout", "-b", "-r", REPO / script]
    for name, value in variables.items():
        command += ["-rd", f"{name}={value}"]
    return run(command, log).strip().splitlines()[-1]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("verilog", type=Path, nargs="+", help="Verilog files, and then the block")
    parser.add_argument("top", help="name of the top module")
    parser.add_argument("--clock", default="", help="name of the clock input, if there is one")
    parser.add_argument("--period", type=float, default=100.0, help="clock period in ns")
    parser.add_argument(
        "--utilization", type=float, default=60.0, help="part of the area for cells, in percent"
    )
    parser.add_argument("--library", default="tt_25C", help="tt_25C, ss_150C, or ff_m40C")
    parser.add_argument("--out", type=Path, help="directory for the results")
    args = parser.parse_args()
    out = (args.out or REPO / "build" / args.top).resolve()
    out.mkdir(parents=True, exist_ok=True)
    library = CELLS / f"freegan_stdcell_{args.library}.lib"

    netlist = synthesize(args, library, out)
    print("Yosys: the netlist is ready", flush=True)
    report = place_and_route(args, library, netlist, out)
    print("OpenROAD: the block is placed and routed", flush=True)
    base = out / args.top
    size = klayout(
        "platform/def_to_gds.py", out / "gds.log", platform=HERE, output=f"{base}.gds",
        **{"def": f"{base}.def"},
    )  # fmt: skip
    print(size)
    drc = klayout("tech/drc/freegan.drc", out / "drc.log",
                  input=f"{base}.gds", report=f"{base}.lyrdb")  # fmt: skip
    print(drc)
    lvs = klayout("tech/lvs/freegan.lvs", out / "lvs.log", input=f"{base}.gds",
                  schematic=f"{base}.cir", report=f"{base}.lvsdb",
                  netlist=f"{base}_extracted.cir")  # fmt: skip
    print(lvs)
    counts = dict(re.findall(r"^  (Total|Fill cell) +(\d+)", report, re.MULTILINE))
    print(f"Cells: {int(counts['Total']) - int(counts.get('Fill cell', 0))}")
    for name, pattern in (
        ("Static power", r"^Total .* (\S+) 100.0%$"),
        ("Longest path", r"^ +(\S+)   data arrival time"),
        ("Slack", r"^ +(-?\S+)   slack"),
        ("Largest drop of vdd", r"^Worstcase IR drop: (\S+) V"),
    ):
        found = re.search(pattern, report, re.MULTILINE)
        unit = {"Static power": "W", "Largest drop of vdd": "V"}
        value = float(found[1]) if found else "not found"
        print(f"{name}: {value:g} {unit.get(name, 'ns')}" if found else f"{name}: {value}")
    return 0 if drc == "DRC: clean" and lvs == "LVS: match" else 1


if __name__ == "__main__":
    sys.exit(main())
