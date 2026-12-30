"""The standard cells of FreeGAN: gates, pins, and sizes.

A gate has a d-mode load at the top, and stacks of e-mode switches between its output and the
ground. The output goes low if all switches of one stack are on. So one switch makes an inverter,
two stacks make a NOR, and one stack of two switches makes a NAND.

A cell is a list of gates. draw_cells.py draws it, and netlist() writes its schematic.
"""

from dataclasses import dataclass, field

UM = "l=2u lgs=2u lgd=2u"


@dataclass(frozen=True)
class Gate:
    """One gate. The widths are for one finger, in micrometers."""

    out: str
    stacks: tuple  # Each stack lists its gate nets, from the ground to the output.
    switch: tuple = (18.0, 1)  # width of one finger, and number of fingers
    load: tuple | None = (6.0, 1)


@dataclass(frozen=True)
class Cell:
    name: str
    inputs: tuple
    outputs: tuple
    gates: tuple
    function: dict = field(default_factory=dict)  # output: Liberty function
    left: tuple = ()  # nets that a wire brings to the left edge
    right: tuple = ()  # and to the right edge


# Two switches in series need twice the width, so that the output low stays the same.
SERIES = (18.0, 2)


def inv(out, a, size=1):
    return Gate(out, ((a,),), (18.0, size), (6.0, size))


def nor(out, *inputs):
    return Gate(out, tuple((a,) for a in inputs))


def nand(out, *inputs):
    return Gate(out, (tuple(inputs),), SERIES)


def mux(out, a, select_a, b, select_b, switch=SERIES, load=(6.0, 1)):
    """An inverting multiplexer: out = not (a and select_a or b and select_b)."""
    return Gate(out, ((a, select_a), (b, select_b)), switch, load)


def flip_flop(series, stage, clock):
    """Return the gates of the flip-flop of yuan2022thesis, Fig. 3-4(c) and Fig. 4-6(b).

    series is the size of the switches in the multiplexers. stage is (switch, load) of the other
    gates, and clock is the same for the clock inverter.
    """
    switch, load = stage
    return (
        Gate("dn", (("d",),), switch, load),
        mux("m1", "dn", "clkn", "q1", "clk", series, load),
        Gate("q1", (("m1",),), switch, load),
        mux("m2", "q1", "clk", "q2", "clkn", series, load),
        Gate("q2", (("m2",),), switch, load),
        Gate("q", (("q2",),), switch, load),
        Gate("clkn", (("clk",),), *clock),
    )


def latch(series, stage, clock):
    """Return the gates of the latch of yuan2022thesis, Fig. 4-6(a). It is open while clk is low."""
    gates = flip_flop(series, stage, clock)
    return (*gates[:3], Gate("q", (("q1",),), *stage), gates[-1])


ONE = (18.0, 1), (6.0, 1)
THREE = (18.0, 3), (6.0, 3)

# The outputs of these two cells never change. A router connects constant inputs to them. The first
# one is a load without a switch, and the second one is a switch that is always on.
TIES = (
    Cell("tieh_x1", (), ("y",), (Gate("y", ()),), {"y": "1"}),
    Cell("tiel_x1", (), ("y",), (Gate("y", (("vdd",),), load=None),), {"y": "0"}),
)
CELLS = (
    Cell("inv_x1", ("a",), ("y",), (inv("y", "a"),), {"y": "!a"}),
    Cell("inv_x2", ("a",), ("y",), (inv("y", "a", 2),), {"y": "!a"}),
    Cell("buf_x2", ("a",), ("y",), (inv("n", "a"), inv("y", "n", 2)), {"y": "a"}),
    Cell("buf_x4", ("a",), ("y",), (inv("n", "a", 2), inv("y", "n", 4)), {"y": "a"}),
    Cell("nor2_x1", ("a", "b"), ("y",), (nor("y", "a", "b"),), {"y": "!(a+b)"}),
    Cell("nor3_x1", ("a", "b", "c"), ("y",), (nor("y", "a", "b", "c"),), {"y": "!(a+b+c)"}),
    Cell("nand2_x1", ("a", "b"), ("y",), (nand("y", "a", "b"),), {"y": "!(a*b)"}),
    Cell("latn_x1", ("d", "clk"), ("q",), latch(SERIES, ONE, THREE)),
    Cell("dff_x1", ("d", "clk"), ("q",), flip_flop(SERIES, ONE, THREE)),
    *TIES,
)

# The published circuits for the prediction test, with the sizes of Section 4.3: 36 um and 12 um.
# The clock inverter is three times larger, from the micrographs in Fig. 4-6.
MIT = (18.0, 2), (12.0, 1)
MIT_CLOCK = (18.0, 6), (12.0, 3)
PUBLISHED = (
    Cell("mit_latch", ("d", "clk"), ("q",), latch(MIT[0], MIT, MIT_CLOCK)),
    Cell("mit_dff", ("d", "clk"), ("q",), flip_flop(MIT[0], MIT, MIT_CLOCK)),
)

# The full adder has nine NOR gates. Both outputs of a full adder are self-dual, so the well-known
# circuit with nine NAND gates also works with NOR gates.
FULL_ADDER = Cell(
    "full_adder", ("a", "b", "ci"), ("s", "co"),
    (
        nor("n1", "a", "b"), nor("n2", "a", "n1"), nor("n3", "b", "n1"), nor("n4", "n2", "n3"),
        nor("n5", "n4", "ci"), nor("co", "n1", "n5"),
        nor("n6", "n4", "n5"), nor("n7", "ci", "n5"), nor("s", "n6", "n7"),
    ),
    left=("a", "b", "ci", "co"), right=("s",),
)  # fmt: skip


def transistors(gate):
    """Yield (name, drain, gate, source, device, finger width, fingers) for one gate."""
    for i, stack in enumerate(gate.stacks):
        below = "gnd"
        for j, name in enumerate(stack):
            above = gate.out if j == len(stack) - 1 else f"{gate.out}_s{i}"
            yield f"e{i}{j}_{gate.out}", above, name, below, "hemt_e", *gate.switch
            below = above
    if gate.load:
        yield f"d_{gate.out}", "vdd", gate.out, gate.out, "hemt_d", *gate.load


def netlist(cell):
    """Return the schematic of a cell as a SPICE subcircuit."""
    lines = [f".subckt {cell.name} {' '.join((*cell.inputs, *cell.outputs))} vdd gnd sub"]
    for gate in cell.gates:
        for name, d, g, s, device, wf, nf in transistors(gate):
            lines.append(f"X{name} {d} {g} {s} sub {device} w={wf * nf:g}u {UM} nf={nf}")
    return "\n".join([*lines, ".ends", ""])
