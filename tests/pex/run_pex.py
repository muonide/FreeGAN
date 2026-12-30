#!/usr/bin/env python3
"""Test the wire extraction in tech/pex/.

- Plates: three squares of metal1 give the capacitance per area of the formula for two layers.
  Three squares of metal4 do the same.
- Four metals: a metal4 plate above a metal3 plate has the capacitance of the oxide between them.
- Inverter: the extraction finds the expected nets, and a finer grid changes little.
- Ring oscillator: the layout is up to date, passes DRC and LVS, and the stored netlists have the
  transistors of the layout.

Run it in the tool container. It takes about one minute.
"""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tech" / "pex"), str(REPO / "tests" / "layout")]
import solve_capacitance as pex  # noqa: E402
from run_layout_tests import drc, klayout, lvs  # noqa: E402

INVERTER = REPO / "examples" / "inverter"
RING = REPO / "examples" / "ring_oscillator"


def plates(metal):
    """The area, the perimeter, and the corners of a plate give three unknowns."""
    stack = pex.read_stack(REPO / "params" / "metal_stack.yaml", {})
    sizes = np.array([40.0, 60.0, 80.0])
    found = []
    for size in sizes:
        plate = [["a", metal, 0, 0, size, size]]
        found.append(pex.Grid(plate, stack, 1.0, 8.0).solve(plate, ["a"])[0, 0])
    per_area = np.linalg.solve(np.stack([sizes**2, 4 * sizes, sizes**0], axis=1), found)[0] * 1e12
    oxide = pex.heights(stack)[metal][0]
    gaps = oxide / stack["eps_oxide"] + stack["gan"] / stack["eps_gan"]
    error = per_area / (pex.EPS0 / (gaps * 1e-6)) - 1
    return "" if abs(error) < 0.01 else f"the capacitance per area is wrong by {100 * error:.1f} %"


def metal3_to_metal4():
    """Two plates of 40 um. The field at the edges adds a little to the plate capacitance."""
    stack = pex.read_stack(REPO / "params" / "metal_stack.yaml", {})
    plates = [["a", "metal3", 0, 0, 40, 40], ["b", "metal4", 0, 0, 40, 40]]
    found = -pex.Grid(plates, stack, 1.0, 8.0).solve(plates, ["a", "b"])[0, 1]
    ideal = pex.EPS0 * stack["eps_oxide"] * 1600e-12 / (stack["oxide4"] * 1e-6)
    ratio = found / ideal
    return "" if 1.0 < ratio < 1.1 else f"found {ratio:.2f} times the plate capacitance"


def extract(cell, folder, step):
    """Return {frozenset of two nets: fF} for one layout."""
    layout, netlist = cell.with_suffix(".gds"), cell.with_suffix(".cir")
    if not lvs(layout, netlist, folder, cell.name):
        raise RuntimeError("LVS does not match")
    nets = folder / "nets.json"
    klayout(REPO / "tech/pex/dump_nets.py", lvsdb=folder / f"{cell.name}.lvsdb", output=nets)
    output = folder / f"{cell.name}_wires.cir"
    subprocess.run(
        [sys.executable, REPO / "tech/pex/solve_capacitance.py", nets,
         folder / f"{cell.name}_extracted.cir", output, "--step", str(step)],
        check=True, capture_output=True,
    )  # fmt: skip
    return capacitors(output)


def capacitors(path):
    found = re.findall(r"^C\d+ (\S+) (\S+) ([\d.e+-]+)f$", path.read_text("utf-8"), re.MULTILINE)
    return {frozenset((a, b)): float(c) for a, b, c in found}


def inverter(folder):
    coarse, fine = (extract(INVERTER / "inverter", folder, step) for step in (1.0, 0.5))
    expected = {frozenset((net, "SUB")) for net in ("in", "out", "vdd", "gnd")}
    if not expected <= set(fine):
        return f"missing capacitors to the substrate: {expected - set(fine)}"
    change = sum(coarse.values()) / sum(fine.values()) - 1
    return "" if abs(change) < 0.15 else f"the grid changes the sum by {100 * change:.0f} %"


def ring(folder):
    new = folder / "ring.gds"
    klayout(RING / "ring.py", output=new)
    for name in ("ring.gds", "ring.cir"):
        if (folder / name).read_bytes() != (RING / name).read_bytes():
            return f"{name} is out of date. Run ring.py."
    errors = drc(new, folder)[1]
    if errors:
        return f"DRC errors: {sorted(errors)}"
    if not lvs(new, RING / "ring.cir", folder, "ring"):
        return "LVS does not match"

    def transistors(path):
        return sorted(re.findall(r"^X\S+ (.*)$", path.read_text("utf-8"), re.MULTILINE))

    wanted = transistors(folder / "ring_extracted.cir")
    for name in ("typical", "thin_oxide", "thick_oxide"):
        stored = RING / f"ring_{name}.cir"
        if transistors(stored) != wanted or len(capacitors(stored)) < 20:
            return f"{stored.name} is out of date. docs/extraction.md has the commands."
    return ""


def main():
    argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    ).parse_args()
    folder = Path(tempfile.mkdtemp(prefix="pex_"))
    failures = 0
    tests = {
        "plates of metal1": lambda: plates("metal1"),
        "plates of metal4": lambda: plates("metal4"),
        "metal3 to metal4": metal3_to_metal4,
        "inverter": lambda: inverter(folder),
        "ring oscillator": lambda: ring(folder),
    }
    for name, test in tests.items():
        try:
            message = test()
        except (RuntimeError, subprocess.SubprocessError) as error:
            message = str(error)
        print(f"FAIL  {name}: {message}" if message else f"PASS  {name}", flush=True)
        failures += bool(message)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
