#!/usr/bin/env python3
"""Find the wire capacitance of the cells, and store the netlists for the simulation.

The script draws each cell, compares it with its schematic, and runs tech/pex/. It writes:

- libs/stdcell/freegan_stdcell_wires.cir: all standard cells
- examples/adder/full_adder_wires.cir: one row of the adder
- validation/mit_latch_wires.cir and validation/mit_dff_wires.cir

Run it in the tool container. All cells take about 30 minutes on four cores.
"""

import argparse
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "tests" / "layout")]
from cells import CELLS, FULL_ADDER, PUBLISHED  # noqa: E402
from run_layout_tests import klayout, lvs  # noqa: E402


def extract(name, folder):
    """Return the netlist of one cell with its wires."""
    # The standard cells are for a chip with four metals, and their oxide covers all of them.
    four = ["--four-metals"] if name in {cell.name for cell in CELLS} else []
    if not lvs(folder / f"{name}.gds", folder / f"{name}.cir", folder, name):
        raise RuntimeError(f"{name}: LVS does not match")
    nets, output = folder / f"{name}.json", folder / f"{name}_wires.cir"
    klayout(REPO / "tech/pex/dump_nets.py", lvsdb=folder / f"{name}.lvsdb", output=nets)
    subprocess.run(
        [sys.executable, REPO / "tech/pex/solve_capacitance.py", nets,
         folder / f"{name}_extracted.cir", output, *four],
        check=True,
    )  # fmt: skip
    area = (folder / f"{name}.cir").read_text(encoding="utf-8").splitlines()[0]
    return f"{area}\n{output.read_text(encoding='utf-8')}"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--jobs", type=int, default=3, help="each large cell needs 1.5 GB")
    parser.add_argument("--library", action="store_true", help="only the standard cells")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="cells_"))
    klayout(HERE / "draw_cells.py", output=folder / "all.gds", folder=folder)
    others = () if args.library else (FULL_ADDER, *PUBLISHED)
    names = [cell.name for cell in (*CELLS, *others)]
    with ThreadPoolExecutor(args.jobs) as pool:
        found = dict(zip(names, pool.map(lambda name: extract(name, folder), names), strict=True))
    library = "\n".join(found[cell.name] for cell in CELLS)
    (HERE / "freegan_stdcell_wires.cir").write_text(library, encoding="utf-8")
    if args.library:
        return
    row = REPO / "examples" / "adder" / "full_adder_wires.cir"
    row.write_text(found["full_adder"], encoding="utf-8")
    for cell in PUBLISHED:
        path = REPO / "validation" / f"{cell.name}_wires.cir"
        path.write_text(found[cell.name], encoding="utf-8")


if __name__ == "__main__":
    main()
