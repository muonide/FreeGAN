#!/usr/bin/env python3
"""Write freegan.rules, the wire capacitance for OpenROAD.

OpenROAD's extractor (OpenRCX) looks at each piece of a wire: the distance to its neighbors, and the
metals above and below it. It finds the capacitance of this case in a table. This script solves the
field for each case, with the solver in tech/pex/.

- The wire has a neighbor on each side, at the distance of the table.
- A metal above or below is a dense grid of wires that cross the wire: half metal, and half space.
- DIAGUNDER is the capacitance to one parallel wire on a higher metal.

A case is one slice of the grid of crossing wires, because the pattern repeats. Run the script in
the tool container. It takes a few minutes. The heights and the permittivities come from
params/metal_stack.yaml, so run it again after a change there.
"""

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

# Each process solves one case. This line must come before the import of NumPy.
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path[:0] = [str(REPO / "tech" / "pex"), str(HERE)]
import solve_capacitance as pex  # noqa: E402
from make_tech_lef import WIDTH, values  # noqa: E402

METALS = (1, 2, 3, 4)
SLICE = 1.0  # um, along the wire. All grids of crossing wires repeat after 1 um or 2 um.
MARGIN = 8.0  # um beside the wires
DISTANCES = {1: (0.5, 1.1, 1.6, 2.7, 4.3, 6.0), 4: (1.0, 2.1, 3.7, 5.3, 8.0)}
DIAGONAL = (0.0, 0.5, 1.1, 1.6, 2.7, 4.3)


def crossing(metal, left, right):
    """Return the wires that cross the slice on one metal. The planes at its ends are mirrors."""
    half = WIDTH[metal] / 2 if metal < 4 else 0.5
    boxes = [["ground", f"metal{metal}", left, 0.0, right, half]]
    if metal < 4:
        boxes.append(["ground", f"metal{metal}", left, SLICE - half, right, SLICE])
    return boxes


def solve(step, metal, others, crossed=()):
    """Return the capacitances of one wire in pF/um: to the ground, and to the other wires.

    others has (metal, distance from edge to edge) for each other wire. A negative distance puts
    the wire on the left side.
    """
    stack = pex.read_stack(REPO / "params" / "metal_stack.yaml", {})
    half = WIDTH[metal] / 2
    wires = [["wire", f"metal{metal}", -half, 0.0, half, SLICE]]
    for other, distance in others:
        # At the distance 0 on another metal, one wire is exactly above the other.
        near = half + abs(distance) if distance or other == metal else -WIDTH[other] / 2
        far = near + WIDTH[other]
        box = (near, far) if distance >= 0 else (-far, -near)
        wires.append(["other", f"metal{other}", box[0], 0.0, box[1], SLICE])
    left = min(w[2] for w in wires) - MARGIN
    right = max(w[4] for w in wires) + MARGIN
    nets = ["wire"] + ["other"] * bool(others)
    for one in crossed:
        wires += crossing(one, left, right)
    nets += ["ground"] * bool(crossed)
    # Without a margin at the ends of the slice, the solver has a mirror there.
    margin = np.array([0.0 if crossed else MARGIN, 0.0])
    matrix = pex.Grid(wires, stack, step, margin, four_metals=True).solve(wires, nets)
    coupling = -matrix[0, 1] if others else 0.0
    return (matrix[0, 0] - coupling) * 1e12 / SLICE, coupling * 1e12 / SLICE


def side_table(step, metal, crossed):
    """Return [(distance, coupling to one neighbor, ground on one side)]."""
    rows = []
    for distance in DISTANCES[4 if metal == 4 else 1]:
        ground, coupling = solve(step, metal, [(metal, distance), (metal, -distance)], crossed)
        rows.append((distance, coupling / 2, ground / 2))
    return rows


def diagonal_table(step, metal, upper):
    """Return [(distance, 0, coupling / 2)] to one wire on a higher metal."""
    return [(d, 0.0, solve(step, metal, [(upper, d)])[1] / 2) for d in DIAGONAL]


def block(title, metal, rows, resistance):
    """Return one table. OpenRCX counts the resistance for each side of a wire, in kiloohm."""
    lines = [title, f"DIST count {len(rows)} width {WIDTH[metal]}"]
    lines += [f"{d:g} {c:.5g} {g:.5g} {resistance:.5g}" for d, c, g in rows]
    return [*lines, "END DIST", ""]


def resistance_tables(metal, ohms):
    """Return the RESOVER tables. The resistance does not change with the neighbors.

    OpenRCX needs a row for each pair of distances, and an empty table for each lower metal.
    """
    distances = (0.0, *DISTANCES[4 if metal == 4 else 1])
    pairs = [(a, b) for i, a in enumerate(distances) for b in distances[i:]]
    lines = block(f"Metal {metal} RESOVER 0", metal, [(a, b, 0) for a, b in pairs], 2 * ohms)
    for lower in range(1, metal):
        lines += block(f"Metal {metal} RESOVER {lower}", metal, [], 0)
    return lines


def text(pool, step):
    stack = values("metal_stack.yaml")
    jobs = {}
    for m in METALS:
        below, above = range(1, m), range(m + 1, 5)
        for low in (0, *below):
            for high in (0, *above):
                crossed = tuple(x for x in (low, high) if x)
                jobs[m, low, high] = pool.submit(side_table, step, m, crossed)
        for high in above:
            jobs[m, "diagonal", high] = pool.submit(diagonal_table, step, m, high)
    lines = ["Extraction Rules for OpenRCX", "", "DIAGMODEL ON", "", f"LayerCount {len(METALS)}",
             "DensityRate 1  0", "", "DensityModel 0", ""]  # fmt: skip
    for m in METALS:
        below, above = range(1, m), range(m + 1, 5)
        ohms = stack[f"sheet_metal{m}"] / WIDTH[m] / 2 / 1e3
        head = [f"WIDTH Table 1 entries:  {WIDTH[m]}", ""]

        def case(title, key, m=m, ohms=ohms):
            return block(f"Metal {m} {title}", m, jobs[key].result(), ohms)

        lines += [f"Metal {m} RESOVER", *head]
        lines += resistance_tables(m, ohms)
        lines += [f"Metal {m} OVER", *head]
        for low in (0, *below):
            lines += case(f"OVER {low}", (m, low, 0))
        if above:
            lines += [f"Metal {m} UNDER", *head]
            for high in above:
                lines += case(f"UNDER {high}", (m, 0, high))
            lines += [f"Metal {m} DIAGUNDER", *head]
            for high in above:
                lines += case(f"DIAGUNDER {high}", (m, "diagonal", high))
        if above and below:
            lines += [f"Metal {m} OVERUNDER", *head]
            for low in below:
                for high in above:
                    lines += case(f"OVER {low} UNDER {high}", (m, low, high))
    # Metal4 has nothing above it.
    lines += [f"Metal 4 {name}\nWIDTH Table 0 entries:  \n" for name in ("UNDER", "DIAGUNDER")]
    return "\n".join([*lines, "END DensityModel 0", ""])


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--step", type=float, default=0.125, help="grid in x and y, in um")
    parser.add_argument("--out", type=Path, default=HERE / "freegan.rules")
    args = parser.parse_args()
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        args.out.write_text(text(pool, args.step), encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
