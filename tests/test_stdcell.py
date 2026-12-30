"""The schematics of the standard cells and of the adder must have the right logic.

These tests treat each transistor as a switch, so they need no simulator.
"""

import itertools
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "libs" / "stdcell"))
from cells import CELLS, FULL_ADDER, PUBLISHED, netlist  # noqa: E402

BITS = 8


def evaluate(cell, nets):
    """Return all nets of a cell without a loop. The values are arrays of True and False."""
    nets = {"vdd": True, **nets}
    for _ in cell.gates:
        for gate in cell.gates:
            if all(name in nets for stack in gate.stacks for name in stack):
                on = [np.logical_and.reduce([nets[a] for a in stack]) for stack in gate.stacks]
                nets[gate.out] = ~np.logical_or.reduce(on)
    return nets


def count(cell):
    return len(re.findall(r"^X", netlist(cell), re.MULTILINE))


def test_functions():
    for cell in CELLS:
        for levels in itertools.product((False, True), repeat=len(cell.inputs)):
            nets = dict(zip(cell.inputs, levels, strict=True))
            for out, function in cell.function.items():
                python = function.replace("!", " not ").replace("+", " or ").replace("*", " and ")
                assert evaluate(cell, nets)[out] == eval(python, {}, nets), cell.name


def test_storage():
    """Clock random data into the latches and the flip-flops."""
    random = np.random.default_rng(1)
    for cell in (*CELLS, *PUBLISHED):
        if "clk" not in cell.inputs:
            continue
        nets = {gate.out: False for gate in cell.gates}
        stored, clock = None, False
        for d, new_clock in random.integers(0, 2, (400, 2)).astype(bool):
            # Change only one input at a time.
            for data, clk in ((nets.get("d", False), new_clock), (d, new_clock)):
                nets |= {"d": data, "clk": clk}
                # The clock inverter is the last gate. Real circuits also need it to be fast.
                for _ in range(10):
                    for gate in reversed(cell.gates):
                        nets[gate.out] = not any(all(nets[a] for a in s) for s in gate.stacks)
                is_latch = "lat" in cell.name
                if (is_latch and not clk) or (not is_latch and clk and not clock):
                    stored = data
                clock = clk
                assert stored is None or nets["q"] == stored, cell.name


def test_published_sizes():
    """The thesis gives the number of transistors."""
    assert {cell.name: count(cell) for cell in PUBLISHED} == {"mit_latch": 13, "mit_dff": 20}


def test_adder():
    """Add all pairs of numbers, with and without a carry."""
    assert count(FULL_ADDER) * BITS == 216
    a, b, carry = (x.ravel() for x in np.mgrid[0 : 1 << BITS, 0 : 1 << BITS, 0:2])
    total, c = np.zeros_like(a), carry.astype(bool)
    for i in range(BITS):
        nets = evaluate(FULL_ADDER, {"a": (a >> i & 1) > 0, "b": (b >> i & 1) > 0, "ci": c})
        total += nets["s"].astype(int) << i
        c = nets["co"]
    assert np.array_equal(total + (c.astype(int) << BITS), a + b + carry)
