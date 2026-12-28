#!/usr/bin/env python3
"""Test the Xschem symbols, and the voltage warnings of the ngspice cards.

For each device, the script draws a small schematic with its symbol and makes a netlist.

- Symbol: the netlist has the device with the right terminals. A transistor has the sizes of the
  model fit.
- Limits of the transistors: ngspice prints no warning at the highest voltages, and a warning for
  each voltage that is above them. The limits in the cards agree with params/ and the process
  specification.

First compile the model with models/mvsg/build.sh. Run it in the tool container.
"""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
CARDS = REPO / "models" / "cards" / "ngspice"
# The highest drain voltage, the parameter with the highest gate voltage, and the fitted sizes.
DEVICES = {
    "hemt_e": (15, "rating.vgs_max", "l=2u lgs=2u lgd=2u"),
    "hemt_d": (15, "rating.vgs_max", "l=2u lgs=2u lgd=2u"),
    "hemt_p": (100, "rating.vgs_power_max", "l=1.3u lgs=0.75u lgd=4u"),
}
PINS = {"d": (20, -40), "g": (-40, 0), "s": (20, 40), "b": (40, 0)}


def parameters():
    files = [REPO / "params" / name for name in ("logic_hemt.yaml", "power_hemt.yaml")]
    items = [item for file in files for item in yaml.safe_load(file.read_text(encoding="utf-8"))]
    return {item["name"]: item["value"] for item in items}


def netlist(device, folder, pins=PINS):
    """Draw a schematic with one device and its default sizes. Return the netlist file."""
    ports = [
        f"C {{devices/iopin.sym}} {x} {y} 0 0 {{name=p{i} lab={name}}}"
        for i, (name, (x, y)) in enumerate(pins.items())
    ]
    symbol = f"C {{freegan/{device}.sym}} 0 0 0 0 {{name=X1}}"
    lines = ["v {xschem version=3.4.8RC file_version=1.3}", symbol, *ports, ""]
    (folder / "one.sch").write_text("\n".join(lines), encoding="utf-8")
    command = ["xschem", "--rcfile", REPO / "tech/xschem/xschemrc", "--no_x", "--quit"]
    command += ["--netlist", "--netlist_path", folder, "--netlist_filename", "one.cir"]
    subprocess.run([*command, folder / "one.sch"], cwd=REPO, check=True, capture_output=True)
    return folder / "one.cir"


def passive_symbols():
    """Return {name: True if the netlist of the symbol is correct}."""
    pins = {"p": (0, -40), "n": (0, 40), "b": (40, 0)}
    results = {}
    for device, sizes in (("res_2deg", "w=5u l=50u"), ("cap_mim", "w=20u l=20u")):
        with tempfile.TemporaryDirectory() as folder:
            text = netlist(device, Path(folder), pins).read_text(encoding="utf-8")
        correct = f"\nX1 p n b {device} {sizes}\n" in text and "\n.subckt one p n b\n" in text
        results[f"{device}: symbol"] = correct
    return results


def warnings(device, cell, vds, vgs, osdi, folder):
    """Simulate the netlist. Return the limits that ngspice reports, for example {"vds": 15}."""
    deck = [
        "* voltage limits", f".include {CARDS / device}.lib", f".include {cell}",
        f"Vd d 0 {vds}", f"Vg g 0 {vgs}", "X1 d g 0 0 one",
        ".options reltol=1e-4 method=gear warn=1",
        ".control", f"pre_osdi {osdi}", "op", "echo finished: $&i(Vd)", ".endc", ".end", "",
    ]  # fmt: skip
    (folder / "deck.cir").write_text("\n".join(deck), encoding="utf-8")
    run = subprocess.run(
        ["ngspice", "-b", folder / "deck.cir"], capture_output=True, text=True, timeout=120
    )
    text = run.stdout + run.stderr
    if not re.search(r"finished: -?\d", text):
        raise RuntimeError(f"ngspice failed:\n{text}")
    found = re.findall(r":(\w+)_limit .*exceeded Bv_max=([\d.]+)", text)
    return {name: float(limit) for name, limit in found}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    values = parameters()
    failures = 0
    for name, passed in passive_symbols().items():
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
        failures += not passed
    for device, (vds, name, sizes) in DEVICES.items():
        vgs = values[name]
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            cell = netlist(device, folder)
            text = cell.read_text(encoding="utf-8")
            line = rf"^X1 d g s b {device} w=\S+ {re.escape(sizes)} nf=\d+$"
            ports = "\n.subckt one d g s b\n" in text
            results = {"symbol": ports and re.search(line, text, re.MULTILINE) is not None}
            for case, (drain, gate, expected) in {
                "at the limits": (vds, vgs, {}),
                "drain above the limit": (vds * 1.1, 0, {"vds": vds}),
                "gate above the limit": (1, vgs * 1.1, {"vgs": vgs}),
            }.items():
                results[case] = warnings(device, cell, drain, gate, osdi, folder) == expected
        for case, passed in results.items():
            print(f"{'PASS' if passed else 'FAIL'}  {device}: {case}")
            failures += not passed
    print(f"{failures} failure(s)" if failures else "All symbols and limits are correct")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
