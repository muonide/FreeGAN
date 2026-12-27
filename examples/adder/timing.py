#!/usr/bin/env python3
"""Find the longest path of the adder with OpenSTA, the Liberty file, and the wires.

The script takes the wires from full_adder_wires.cir. The Liberty delays already have the wires
inside the cells, so it subtracts them. Run it in the tool container.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CELLS = HERE.parents[1] / "libs" / "stdcell"
CARRY = 4.0  # fF, as in simulate.py
BITS = 8
# The gates of adder.v: output net, and the nets at the inputs a and b.
GATES = {
    "n1": ("a", "b"), "n2": ("a", "n1"), "n3": ("b", "n1"), "n4": ("n2", "n3"),
    "n5": ("n4", "ci"), "co": ("n1", "n5"), "n6": ("n4", "n5"), "n7": ("ci", "n5"),
    "s": ("n6", "n7"),
}  # fmt: skip


def capacitance(text):
    """Return {net: sum of its capacitors in fF}."""
    total = {}
    for one, two, value in re.findall(r"^C\d+ (\S+) (\S+) ([\d.e+-]+)f$", text, re.MULTILINE):
        for net in (one, two):
            total[net] = total.get(net, 0.0) + float(value)
    return total


def names(text):
    """Return {net of adder.v: net of the extracted row}, from the inputs of each gate."""
    inputs = {}
    for drain, gate in re.findall(r"^X\S+ (\S+) (\S+) gnd SUB hemt_e", text, re.MULTILINE):
        inputs.setdefault(drain, set()).add(gate)
    found = {"a": "a", "b": "b", "ci": "ci"}
    while len(found) < len(GATES) + 3:
        for net, pins in GATES.items():
            wanted = {found.get(pin) for pin in pins}
            matches = [out for out, gates in inputs.items() if gates == wanted]
            if matches:
                found[net] = matches[0]
    return found


def extra_wires():
    """Return {net of one row: fF} without the wires inside the cells."""
    row = (HERE / "full_adder_wires.cir").read_text(encoding="utf-8")
    library = (CELLS / "freegan_stdcell_wires.cir").read_text(encoding="utf-8")
    cell = capacitance(re.search(r"\.SUBCKT nor2_x1.*?\.ENDS", library, re.DOTALL)[0])
    wires, extracted = capacitance(row), names(row)
    result = {}
    for net, name in extracted.items():
        inside = cell["y"] if net in GATES else 0.0
        inside += sum(
            cell[pin] for g in GATES.values() for pin, n in zip("ab", g, strict=True) if n == net
        )
        result[net] = max(wires[name] - inside, 0.0)
    return result


def spef():
    """Return the wires of the adder as one capacitor for each net."""
    row = extra_wires()
    gates = {net: f"g{i + 1}" for i, net in enumerate(GATES)}  # the order of adder.v
    loads = {
        net: [
            f"{gates[g]}:{pin}"
            for g, nets in GATES.items()
            for pin, n in zip("ab", nets, strict=True)
            if n == net
        ]
        for net in [*GATES, "ci"]
    }
    nets = []  # (net, driver, loads, fF)
    for i in range(BITS):
        here = f"bit{i}/"
        for net in GATES:
            pins, value = [here + pin for pin in loads[net]], row[net]
            name = here + net
            if net == "s":
                name = f"s[{i}]"
            elif net == "co" and i < BITS - 1:
                name = f"c[{i + 1}]"
                pins = [f"bit{i + 1}/{pin}" for pin in loads["ci"]]
                value += CARRY + row["ci"]
            elif net == "co":
                name = "co"
            nets.append((name, f"{here}{gates[net]}:y", pins, value))
    header = """*SPEF "IEEE 1481-1998"
*DESIGN "adder8"
*DATE ""
*VENDOR ""
*PROGRAM "timing.py"
*VERSION "1"
*DESIGN_FLOW ""
*DIVIDER /
*DELIMITER :
*BUS_DELIMITER [ ]
*T_UNIT 1 NS
*C_UNIT 1 FF
*R_UNIT 1 OHM
*L_UNIT 1 HENRY
"""
    blocks = []
    for net, driver, pins, value in nets:
        # OpenSTA wants a resistor to each input. 0.001 ohm has no effect.
        lines = [f"*D_NET {net} {value:.2f}", "*CONN", f"*I {driver} O"]
        lines += [f"*I {pin} I" for pin in pins]
        lines += ["*CAP", f"1 {driver} {value:.2f}", "*RES"]
        lines += [f"{k} {driver} {pin} 0.001" for k, pin in enumerate(pins, 1)]
        blocks.append("\n".join([*lines, "*END\n"]))
    return header + "\n".join(blocks)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--library", default="tt_25C", help="tt_25C, ss_150C, or ff_m40C")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        wires, script = Path(folder, "adder.spef"), Path(folder, "timing.tcl")
        wires.write_text(spef(), encoding="utf-8")
        script.write_text(f"""
read_liberty {CELLS}/freegan_stdcell_{args.library}.lib
read_verilog {HERE}/adder.v
link_design adder8
create_clock -name reference -period 100
set_input_delay 0 -clock reference [all_inputs]
set_output_delay 0 -clock reference [all_outputs]
set_input_transition 0.4 [all_inputs]
set_load 0.1 [all_outputs]
read_spef {wires}
report_parasitic_annotation
puts "Longest path"
report_checks -digits 2
puts "Paths of simulate.py, from the carry input"
report_checks -from ci -to co -format end -digits 2
report_checks -from ci -to s[7] -format end -digits 2
""", encoding="utf-8")  # fmt: skip
        subprocess.run(["sta", "-no_splash", "-exit", script], check=True)


if __name__ == "__main__":
    main()
