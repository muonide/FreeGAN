#!/usr/bin/env python3
"""Make the simulator versions of the MVSG_CMC 3.2.0 Verilog-A source.

mvsg_ngspice.va is for OpenVAF and ngspice. It has one corrected statement.
mvsg_xyce.va is for Xyce. It also has the edits that Xyce's Verilog-A compiler (ADMS) needs.

The device equations stay the same. The Xyce version has no dynamic trapping and no gm dispersion.
Each edit must match the released source exactly, or the script stops.
"""

import argparse
import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "mvsg_cmc_3.2.0.va"
NOTE = """\
// MODIFIED FILE. FreeGAN changed this copy of mvsg_cmc_3.2.0.va.
// models/mvsg/make_variants.py makes this file and lists every change.
"""


def replace(text, old, new):
    """Replace old with new. Stop if old does not occur exactly once."""
    found = text.count(old)
    if found != 1:
        raise SystemExit(f"expected 1 match, found {found}: {old[:70]!r}")
    return text.replace(old, new)


def cut(text, start, end, new=""):
    """Replace the text from start up to end. Keep end."""
    first = text.index(start)
    return text[:first] + new + text[text.index(end, first) :]


def for_ngspice(text):
    """Write the p-GaN junction capacitor as ddt(Q(V)) instead of C(V)*ddt(V).

    The two forms agree for V(gi2,gi2p) > -vcsh0. The charge form conserves charge.
    It also removes a timestep failure at the start of ngspice transients.
    """
    return replace(
        text,
        "I(gi2,gi2p)    <+ csh * ddt(V(gi2,gi2p));",
        "I(gi2,gi2p)    <+ ddt(type * 2.0 * csh0 * w * ngf"
        " * sqrt( vcsh0 + mmax(type * V(gi2,gi2p),-vcsh0) ));",
    )


def for_xyce(text):
    """Apply the ngspice correction and the edits for ADMS."""
    text = for_ngspice(text)

    # Xyce has MVSG 1.1.0 built in. A second name keeps the two apart.
    text = replace(text, "module mvsg_cmc (", "module mvsg_cmc_320 (")

    # ADMS does not let an analog function read a module parameter. Pass flagsp as an argument.
    arguments = "vtzeta,dibsat,epsilon,vzeta,lambda,ngf,type, trapfracdl;"
    for keyword in ("input ", "real  "):
        text = replace(text, keyword + arguments, keyword + arguments[:-1] + ",flagsp;")
    text, count = re.subn(r"(= calc_iq\([^;]*)\);", r"\1,flagsp);", text)
    if count != 11:
        raise SystemExit(f"expected 11 calls of calc_iq, found {count}")

    # ADMS cannot parse $simparam in a parameter default.
    text = replace(text, '$simparam("minr",1m)', "1.0e-3")

    # ADMS needs a statement after this condition.
    text = replace(
        text,
        "if ($port_connected(dt) == 0);",
        "if ($port_connected(dt) == 0) begin\n        tsh = 0;\n    end",
    )

    # Xyce decides on collapsed nodes once for each instance.
    # Move the resistances in these conditions to the start of the instance.
    start = text.index("    if (flagres==0) begin\n        rcs_w")
    resistances = text[start : text.index("    if (rcs_w >= minr ) begin", start)]
    text = replace(text, resistances, "")
    gate_line = re.compile(r"^    rg[12]  +=.*\n", re.MULTILINE)
    resistances += "".join(gate_line.findall(text))
    text = gate_line.sub("", text)
    marker = "    // Temperature dependence of voltage independent terms\n"
    text = replace(text, marker, f"    @(initial_instance) begin\n{resistances}    end\n\n{marker}")

    # ADMS cannot switch a branch between a voltage source and a current source.
    # Remove dynamic trapping (trapselect 1 and 2) and gm dispersion, which need this.
    text = cut(
        text,
        "    if ( trapselect    == 1) begin",
        "    // Determine drain-source and gate-source voltage for DAR transistor",
    )
    text = cut(
        text,
        "    idsrf              = V(xt2);",
        "    I(gi2p,si)          <+ ddt(qgs)",
        "    I(di,si)        <+ ids + gmin * V(di,si);\n",
    )
    trap_nodes = "tr, tr1, dtrapin, dtrapin2, dtrapin3, gtrapin, gtrapin2, gtrapin3"
    text = replace(text, f"electrical {trap_nodes};\n", "")
    text = replace(text, "electrical xt1, xt2;\n", "")

    # Xyce can collapse each internal node only once. Turn the source side chain round.
    chain = ["si", "fps1", "fps2", "fps3", "fps4", "src"]
    for a, b in zip(chain, chain[1:], strict=False):
        text, count = re.subn(rf"V\({a},{b}\)( +<\+ 0;)", rf"V({b},{a})\1", text)
        if count != 1:
            raise SystemExit(f"expected 1 collapse of ({a},{b}), found {count}")
    return text


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("out", type=Path, help="output directory")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    for name, edit in (("mvsg_ngspice.va", for_ngspice), ("mvsg_xyce.va", for_xyce)):
        (out / name).write_text(NOTE + edit(source), encoding="utf-8")


if __name__ == "__main__":
    main()
