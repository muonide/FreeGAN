#!/usr/bin/env python3
"""Find the capacitance between the nets of a layout, and add it to the extracted netlist.

The script solves the Laplace equation in three dimensions on a grid of boxes. The input is the
file from dump_nets.py and the layer stack in params/metal_stack.yaml.

The transistor models already have the capacitance between the terminals of a transistor. So the
script solves the problem twice: once for all conductors, and once for the transistors alone. It
adds only the difference between two nets, and the full capacitance to the substrate, which the
models do not have.
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import yaml
from scipy.sparse.linalg import LinearOperator, cg, splu

REPO = Path(__file__).resolve().parents[2]
EPS0 = 8.854e-12
SUBSTRATE = "SUB"
DEVICE_LAYERS = ("access", "channel", "ohmic", "gate_e", "gate_d")


def read_stack(path, changes):
    """Return {name: value} without the prefix "stack.". Lengths are in micrometers."""
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    stack = {r["name"].removeprefix("stack."): float(r["value"]) for r in rows}
    unknown = set(changes) - set(stack)
    if unknown:
        raise SystemExit(f"{path.name} does not have {sorted(unknown)}")
    return stack | changes


def heights(stack):
    """Return {layer: (bottom, top)} in micrometers. The surface of the AlGaN is at 0."""
    sheet = (-0.05, 0.0)
    metal1 = stack["oxide1"], stack["oxide1"] + stack["metal1"]
    metal2 = metal1[1] + stack["oxide2"], metal1[1] + stack["oxide2"] + stack["metal2"]
    metal3 = metal2[1] + stack["oxide3"], metal2[1] + stack["oxide3"] + stack["metal3"]
    metal4 = metal3[1] + stack["oxide4"], metal3[1] + stack["oxide4"] + stack["metal4"]
    return {
        "access": sheet, "channel": sheet,
        "ohmic": (0.0, stack["ohmic"]),
        "gate_e": (0.0, stack["gate"]), "gate_d": (0.0, stack["gate"]),
        "contact": (0.0, metal1[0]), "metal1": metal1,
        "via1": (metal1[1], metal2[0]), "metal2": metal2,
        "via2": (metal2[1], metal3[0]), "metal3": metal3,
        "via3": (metal3[1], metal4[0]), "metal4": metal4,
    }  # fmt: skip


def used_levels(stack, conductors, four_metals=False):
    """Return the heights without metal3 and metal4 if the layout does not use them.

    A chip has two metals or four, so the oxide on top is above metal2 or above metal4. four_metals
    says that a cell without the upper metals is for a chip with four.
    """
    levels = heights(stack)
    upper = ("via2", "metal3", "via3", "metal4")
    if four_metals or any(c[1] in upper for c in conductors):
        return levels
    return {name: level for name, level in levels.items() if name not in upper}


def z_grid(stack, levels, step):
    """Return the z positions of the grid lines. They are fine near the metals."""
    fixed = {-stack["gan"], *(v for pair in levels.values() for v in pair)}
    top = max(high for _, high in levels.values())
    fixed |= {top + stack["passivation"], top + stack["passivation"] + 10.0}
    lines = []
    fixed = sorted(fixed)
    for low, high in zip(fixed, fixed[1:], strict=False):
        size = step if low >= -0.05 and high <= top + stack["passivation"] else 4 * step
        lines += list(np.linspace(low, high, max(1, round((high - low) / size)) + 1)[:-1])
    return np.array([*lines, fixed[-1]])


class Grid:
    """The boxes of the grid, their permittivity, and the Laplace equation."""

    def __init__(self, conductors, stack, step, margin, four_metals=False):
        boxes = np.array([c[2:] for c in conductors])
        self.step = step
        self.origin = boxes[:, :2].min(axis=0) - margin
        size = boxes[:, 2:].max(axis=0) + margin - self.origin
        self.levels = used_levels(stack, conductors, four_metals)
        self.z = z_grid(stack, self.levels, min(step, 0.2))
        self.shape = (*np.ceil(size / step).astype(int), len(self.z) - 1)
        middle = (self.z[1:] + self.z[:-1]) / 2
        oxide_top = max(high for _, high in self.levels.values()) + stack["passivation"]
        self.eps = np.where(
            middle < 0, stack["eps_gan"], np.where(middle < oxide_top, stack["eps_oxide"], 1.0)
        )

    def make_matrix(self, owner):
        """Return the matrix in farads. The substrate below the grid has the potential 0.

        Each box has a resistance from its center to each face. A conductor has none, so its
        surface is exactly at the face of the box.
        """
        dz = np.diff(self.z) * 1e-6
        dx = self.step * 1e-6
        empty = owner.reshape(self.shape) < 0
        sideways = empty * (dx / 2 / (EPS0 * self.eps * dz * dx))
        upward = empty * (dz / 2 / (EPS0 * self.eps * dx * dx))
        number = np.arange(empty.size).reshape(self.shape)
        rows, columns, values = [], [], []
        for axis, half in ((0, sideways), (1, sideways), (2, upward)):
            low = [slice(None)] * 3
            high = [slice(None)] * 3
            low[axis], high[axis] = slice(None, -1), slice(1, None)
            low, high = tuple(low), tuple(high)
            total = half[low] + half[high]
            use = total > 0  # Two boxes of conductors need no link.
            rows.append(number[low][use])
            columns.append(number[high][use])
            values.append(1 / total[use])
        i, j, v = (np.concatenate(part) for part in (rows, columns, values))
        n = empty.size
        diagonal = np.bincount(i, v, n) + np.bincount(j, v, n)
        bottom = upward[:, :, 0]
        diagonal[number[:, :, 0].ravel()] += 1 / bottom.ravel()
        links = sp.csr_matrix((-v, (i, j)), (n, n))
        return (links + links.T + sp.diags(diagonal)).tocsr()

    def mark(self, conductors, nets):
        """Return the net number of each box of the grid, or -1. The box center decides."""
        owner = np.full(self.shape, -1, dtype=np.int16)
        middle = (self.z[1:] + self.z[:-1]) / 2
        for net, layer, *box in conductors:
            low, high = self.levels[layer]
            k = (middle > low) & (middle < high)
            i0, j0 = np.ceil((np.array(box[:2]) - self.origin) / self.step - 0.5).astype(int)
            i1, j1 = np.ceil((np.array(box[2:]) - self.origin) / self.step - 0.5).astype(int)
            owner[i0 : max(i1, i0 + 1), j0 : max(j1, j0 + 1), k] = nets.index(net)
        return owner.ravel()

    def solve(self, conductors, nets):
        """Return the capacitance matrix of the nets in farads, with the substrate as ground."""
        owner = self.mark(conductors, nets)
        matrix = self.make_matrix(owner)
        free = np.flatnonzero(owner < 0)
        a = matrix[free][:, free]
        fixed = np.flatnonzero(owner >= 0)
        links = matrix[free][:, fixed]
        voltage = sp.csr_matrix(
            (np.ones(len(fixed)), (np.arange(len(fixed)), owner[fixed])), (len(fixed), len(nets))
        )
        right = -(links @ voltage).toarray()
        # Exact solutions of the columns make a good start for each step, because the grid is
        # much finer in z than in x and y.
        lower = sp.tril(sp.triu(a, -1), 1).tocsc()
        columns = splu(lower, permc_spec="NATURAL", diag_pivot_thresh=0)
        helper = LinearOperator(a.shape, columns.solve)
        phi = np.empty_like(right)
        for n in range(len(nets)):
            phi[:, n], failed = cg(a, right[:, n], rtol=1e-5, maxiter=5000, M=helper)
            if failed:
                raise RuntimeError(f"no solution for {nets[n]}")
        own = matrix[fixed][:, fixed]
        charge = voltage.T @ (own @ voltage).toarray() + voltage.T @ (links.T @ phi)
        return (charge + charge.T) / 2


def wires(conductors, stack, step, margin, four_metals=False):
    """Return {(net, net): farads} for the capacitance that the transistor models do not have."""
    nets = sorted({c[0] for c in conductors})
    grid = Grid(conductors, stack, step, margin, four_metals)
    full = grid.solve(conductors, nets)
    device = grid.solve(
        [c for c in conductors if c[1] in DEVICE_LAYERS and on_device(c, conductors)], nets
    )
    result = {}
    for i, a in enumerate(nets):
        result[a, SUBSTRATE] = full[i].sum()
        for j in range(i):
            result[nets[j], a] = -(full[i, j] - device[i, j])
    return result


def on_device(conductor, conductors):
    """Return True for the parts of a transistor, not for a gate line beside the active area."""
    if not conductor[1].startswith("gate"):
        return True
    _, _, left, bottom, right, top = conductor
    return any(
        c[1] == "channel" and c[2] < right and left < c[4] and c[3] < top and bottom < c[5]
        for c in conductors
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("nets", type=Path, help="file from dump_nets.py")
    parser.add_argument("netlist", type=Path, help="extracted netlist from the LVS deck")
    parser.add_argument("output", type=Path, help="new netlist with the capacitors")
    parser.add_argument("--stack", type=Path, default=REPO / "params" / "metal_stack.yaml")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="change a value of the stack, for example oxide1=0.3")  # fmt: skip
    parser.add_argument("--step", type=float, default=0.5, help="grid in x and y, in um")
    parser.add_argument("--margin", type=float, default=8.0, help="space around the layout, in um")
    parser.add_argument(
        "--four-metals", action="store_true",
        help="the cell is for a chip with four metals, also if it does not use the upper ones",
    )  # fmt: skip
    parser.add_argument(
        "--smallest", type=float, default=0.01, help="leave out less than this, in fF"
    )
    args = parser.parse_args()
    changes = {k: float(v) for k, v in (text.split("=") for text in args.set)}
    stack = read_stack(args.stack, changes)
    conductors = json.loads(args.nets.read_text(encoding="utf-8"))
    found = wires(conductors, stack, args.step, args.margin, args.four_metals)

    lines = ["* Wire capacitance from tech/pex/solve_capacitance.py"]
    for (a, b), value in found.items():
        femto = value * 1e15
        if femto >= args.smallest:
            lines.append(f"C{len(lines)} {a} {b} {femto:.4g}f")
    text = args.netlist.read_text(encoding="utf-8")
    text, count = re.subn(r"^\.ENDS", "\n".join([*lines, ".ENDS"]), text, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit("the netlist must have one subcircuit")
    # KLayout names a net without a label "$1". In a netlist for ngspice, "$" starts a comment.
    text = re.sub(r"(?<=\s)\\?\$(?=\d)", "net_", text)
    args.output.write_text(text, encoding="utf-8")
    print(f"{len(lines) - 1} capacitors, {sum(found.values()) * 1e15:.1f} fF in total")


if __name__ == "__main__":
    main()
