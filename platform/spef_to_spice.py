#!/usr/bin/env python3
"""Write a SPICE netlist of a routed block, with the resistance and the capacitance of its wires.

    platform/spef_to_spice.py build/adder8/adder8

The script reads <block>.cir and <block>.spef, and writes <block>_wires.cir. The cells come from
libs/stdcell/freegan_stdcell_wires.cir. The supply lines have no resistance.
"""

import argparse
import re
from pathlib import Path

CELLS = Path(__file__).resolve().parent.parent / "libs/stdcell/freegan_stdcell_wires.cir"

CHANGES = str.maketrans("[]/$", "__._")


def read_spef(text):
    """Return [(resistor or capacitor, node, node, value)] and the node of each pin."""
    names = dict(re.findall(r"^(\*\d+) (\S+)$", text, re.MULTILINE))
    parts, pins = [], {}

    def node(word):
        """Return the SPICE name of a node: a port, a pin of a cell, or a point on a wire."""
        head, _, tail = word.partition(":")
        # The same names as in write_netlist.tcl.
        name = names.get(head, head).replace("\\", "").translate(CHANGES)
        return f"{name}__{tail}" if tail else name

    for body in re.findall(r"^\*D_NET \S+ \S+\n(.*?)^\*END", text, re.MULTILINE | re.DOTALL):
        own = set(re.findall(r"^\*[IP] (\S+)", body, re.MULTILINE))
        own |= {n for pair in re.findall(r"^\d+ (\S+) (\S+) \S+ *$", body.partition("*RES")[2],
                                         re.MULTILINE) for n in pair}  # fmt: skip
        capacitors, _, resistors = body.partition("*CAP")[2].partition("*RES")
        for line in capacitors.splitlines():
            _, *nodes, value = line.split() or ["", "0"]
            if len(nodes) == 1:
                parts.append(("C", node(nodes[0]), "0", float(value) * 1e-12))
            elif len(nodes) == 2:
                # Both nets list the capacitance between them. Take half from each one.
                parts.append(("C", *map(node, nodes), float(value) * 0.5e-12))
        for line in resistors.splitlines():
            if line.strip():
                _, one, two, value = line.split()
                parts.append(("R", node(one), node(two), max(float(value), 1e-3)))
        pins |= {tuple(node(n).rsplit("__", 1)): node(n) for n in own if ":" in n}
    return parts, pins


def convert(base):
    """Return the netlist with wires of one routed block."""
    text = base.with_suffix(".cir").read_text(encoding="utf-8")
    parts, pins = read_spef(base.with_suffix(".spef").read_text(encoding="utf-8"))
    cells = CELLS.read_text(encoding="utf-8")
    order = {
        name: words.split() for name, words in re.findall(r"^\.SUBCKT (\S+) (.*)$", cells, re.M)
    }
    text = re.sub(r"\n\+", "", text)
    head = re.search(r"^\.subckt (.*)$", text, re.MULTILINE)[1]
    schematic = CELLS.with_name("freegan_stdcell.cir").read_text(encoding="utf-8")
    drawn = {
        name: words.split() for name, words in re.findall(r"^\.subckt (\S+) (.*)$", schematic, re.M)
    }
    lines = []
    for line in re.findall(r"^X.*$", text, re.MULTILINE):
        name, *nets, cell = line.split()
        if cell not in order:  # A filler has no transistors.
            continue
        found = dict(zip(drawn[cell], nets, strict=True))
        found |= {pin: pins[name[1:], pin] for pin in drawn[cell] if (name[1:], pin) in pins}
        found["SUB"] = found["sub"]
        lines.append(f"{name} {' '.join(found[pin] for pin in order[cell])} {cell}")
    lines += [f"{kind}w{i} {a} {b} {value:.5g}" for i, (kind, a, b, value) in enumerate(parts)]
    return "\n".join([cells, f".subckt {head}", *lines, ".ends", ""])


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("base", type=Path, help="the results of place_and_route.py, with no suffix")
    base = parser.parse_args().base
    output = base.with_name(f"{base.name}_wires.cir")
    output.write_text(convert(base), encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
