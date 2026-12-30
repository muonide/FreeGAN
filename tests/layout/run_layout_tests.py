#!/usr/bin/env python3
"""Test the DRC deck, the LVS deck, the Pcells, and the inverter with KLayout.

- Rules: the deck, docs/design_rules.md, and params/design_rules.yaml have the same rules.
- DRC: each layout with a deliberate error gives exactly the expected rule IDs. The correct
  layouts give none. Each rule has at least one error layout.
- LVS: correct netlists match, and each wrong netlist or layout does not match.
- Pcells: 64 sizes of each Pcell pass DRC and LVS.
- Filter: the example with the resistor, the capacitor, and the pads passes DRC and LVS. A netlist
  with a wrong size, or with the plates of the capacitor exchanged, does not match.
- Inverter: the GDS file in examples/ is up to date, and passes DRC and LVS.

Run it in the tool container.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
TESTS = REPO / "tests" / "layout"
INVERTER = REPO / "examples" / "inverter"
NETLIST = INVERTER / "inverter.cir"

# Wrong netlists: the inverter with one change. LVS must not accept any of them.
WRONG_NETLISTS = {
    "switch width": ("w=36u", "w=35u"),
    "gate length": ("l=2u lgs=2u lgd=2u nf=2", "l=2.05u lgs=2u lgd=2u nf=2"),
    "gate-to-source spacing": ("lgs=2u lgd=2u nf=2", "lgs=2.5u lgd=2u nf=2"),
    "gate-to-drain spacing": ("lgd=2u nf=1", "lgd=2.5u nf=1"),
    "finger count": ("nf=2", "nf=1"),
    "e-mode load": ("hemt_d", "hemt_e"),
    "gate of the load at the supply": ("Xload vdd out out", "Xload vdd vdd out"),
    "drain and source exchanged": ("Xswitch out in gnd", "Xswitch gnd in out"),
    "missing load": ("Xload", "* Xload"),
}


def klayout(script, **variables):
    """Run a KLayout script and return its output."""
    command = ["klayout", "-b", "-r", str(script)]
    for name, value in variables.items():
        command += ["-rd", f"{name}={value}"]
    run = subprocess.run(command, capture_output=True, text=True, timeout=300)
    text = run.stdout + run.stderr
    if run.returncode != 0 or "ERROR" in text:
        raise RuntimeError(f"{Path(script).name} failed:\n{text}")
    return text


def drc(layout, folder):
    """Return (all rule IDs of the deck, the rule IDs with an error)."""
    report = folder / f"{layout.stem}.lyrdb"
    text = klayout(REPO / "tech" / "drc" / "freegan.drc", input=layout, report=report)
    root = ElementTree.parse(report).getroot()
    rules = {item.text for item in root.findall("categories/category/name")}
    found = {item.text.strip("'") for item in root.findall("items/item/category")}
    printed = set(re.findall(r"([A-Z][A-Z0-9]*\.\d+) \(\d+\)", text))
    if printed != found or ("DRC: clean" in text) != all(r.startswith("FIT") for r in found):
        raise RuntimeError(f"the printed summary does not agree with the report:\n{text}")
    return rules, found


def lvs_text(layout, netlist, folder, name):
    """Return the lines that the LVS deck prints."""
    return klayout(
        REPO / "tech" / "lvs" / "freegan.lvs",
        input=layout, schematic=netlist,
        report=folder / f"{name}.lvsdb", netlist=folder / f"{name}_extracted.cir",
    ).splitlines()  # fmt: skip


def lvs(layout, netlist, folder, name):
    """Return True if the layout and the netlist match."""
    return "LVS: match" in lvs_text(layout, netlist, folder, name)


def expect(actual, expected):
    """Return an empty text if the values are equal, or a message."""
    return "" if actual == expected else f"found {actual}, expected {expected}"


def rule_values():
    """Return ({rule: value} in the document, {rule: value} in the parameter file)."""
    text = (REPO / "docs" / "design_rules.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| ([A-Z][A-Z0-9]*\.\d+) \|.*\| (\S+) \|", text, flags=re.MULTILINE)
    document = {rule: None if value == "—" else float(value) for rule, value in rows}
    params = yaml.safe_load((REPO / "params" / "design_rules.yaml").read_text(encoding="utf-8"))
    values = {p["name"].removeprefix("drc.").upper(): p["value"] for p in params}
    return document, values


def rule_tests(folder, cases):
    document, params = rule_values()

    def deck():
        rules, _ = drc(INVERTER / "inverter.gds", folder)
        return expect(sorted(rules), sorted(document))

    with_value = {rule: value for rule, value in document.items() if value is not None}
    tested = {rule for rules in cases.values() for rule in rules}
    return {
        "rules: deck and document": deck,
        "rules: values in document and params": lambda: expect(with_value, params),
        "rules: each has an error layout": lambda: expect(sorted(document.keys() - tested), []),
    }


def drc_tests(folder, cases):
    return {
        f"drc: {name}": lambda name=name, rules=rules: expect(
            sorted(drc(folder / f"{name}.gds", folder)[1]), rules
        )
        for name, rules in cases.items()
    }


def lvs_tests(folder):
    inverter = INVERTER / "inverter.gds"
    tests = {
        "lvs: metal2 drain": lambda: expect(
            lvs(folder / "metal2_drain.gds", folder / "metal2_drain.cir", folder, "metal2"), True
        )
    }
    # The layout is a power transistor, so a netlist with a logic transistor must not match.
    power = folder / "power.gds"
    for device, match in (("hemt_p", True), ("hemt_e", False)):
        tests[f"lvs: power transistor as {device}"] = lambda device=device, match=match: expect(
            lvs(power, folder / f"power_{device}.cir", folder, f"power_{device}"), match
        )
    for name, match in (("four_metals", True), ("four_metals_with_open", False)):
        tests[f"lvs: {name}"] = lambda name=name, match=match: expect(
            lvs(folder / f"{name}.gds", folder / "four_metals.cir", folder, name), match
        )
    for name in ("inverter_with_short", "inverter_with_open"):
        tests[f"lvs: {name}"] = lambda name=name: expect(
            lvs(folder / f"{name}.gds", NETLIST, folder, name), False
        )
    # The connections match in these layouts, so the deck must say what is wrong.
    port = "LVS error: the net of port"
    high_voltage = folder / "logic_on_high_voltage.cir"
    for name, netlist, errors in (
        ("inverter_with_exchanged_labels", NETLIST,
         [f"{port} IN has the label VDD in the layout",
          f"{port} VDD has the label IN in the layout"]),
        ("inverter_without_a_label", NETLIST, [f"{port} OUT has no label in the layout"]),
        ("logic_on_high_voltage", high_voltage,
         ["LVS error: terminal D of a HEMT_E is on the 100 V net d"]),
    ):  # fmt: skip
        tests[f"lvs: {name}"] = lambda name=name, netlist=netlist, errors=errors: expect(
            [
                line
                for line in lvs_text(folder / f"{name}.gds", netlist, folder, name)
                if line.startswith("LVS")
            ],
            [*errors, "LVS: no match"],
        )
    for name, (old, new) in WRONG_NETLISTS.items():
        text = NETLIST.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{old!r} must be in the netlist once"
        wrong = folder / f"wrong_{name.replace(' ', '_')}.cir"
        wrong.write_text(text.replace(old, new), encoding="utf-8")
        tests[f"lvs: wrong {name}"] = lambda wrong=wrong: expect(
            lvs(inverter, wrong, folder, wrong.stem), False
        )
    return tests


def pcell_tests(folder):
    tests = {}
    for device in ("hemt_e", "hemt_d", "hemt_p", "res_2deg", "cap_mim"):
        layout = folder / f"{device}.gds"
        # A size outside the fitted range is legal, so ignore the FIT warnings.
        tests[f"pcell: {device} drc"] = lambda layout=layout: expect(
            sorted(rule for rule in drc(layout, folder)[1] if not rule.startswith("FIT")), []
        )
        tests[f"pcell: {device} lvs"] = lambda layout=layout: expect(
            lvs(layout, layout.with_suffix(".cir"), folder, layout.stem), True
        )
    return tests


def inverter_tests(folder):
    layout = INVERTER / "inverter.gds"

    def up_to_date():
        klayout(INVERTER / "inverter.py", output=folder / "new.gds")
        same = (folder / "new.gds").read_bytes() == layout.read_bytes()
        return "" if same else "inverter.gds is out of date. Run inverter.py."

    return {
        "inverter: file is up to date": up_to_date,
        "inverter: drc": lambda: expect(sorted(drc(layout, folder)[1]), []),
        "inverter: lvs": lambda: expect(lvs(layout, NETLIST, folder, "inverter"), True),
    }


def filter_tests(folder):
    """The low-pass filter in examples/ has a resistor, a capacitor, and three pads."""
    source = REPO / "examples" / "rc_filter"
    layout, netlist = folder / "rc_filter.gds", source / "rc_filter.cir"
    klayout(source / "rc_filter.py", output=layout)
    tests = {
        "filter: drc": lambda: expect(sorted(drc(layout, folder)[1]), []),
        "filter: lvs": lambda: expect(lvs(layout, netlist, folder, "filter"), True),
    }
    for name, old, new, match in (
        ("ends of the resistor exchanged", "Xr in out", "Xr out in", True),
        ("sides of the capacitor exchanged", "w=57.5u l=58u", "w=58u l=57.5u", True),
        ("plates of the capacitor exchanged", "Xc out gnd", "Xc gnd out", False),
        ("wrong length of the resistor", "l=106.7u", "l=106.6u", False),
        ("wrong side of the capacitor", "l=58u", "l=58.1u", False),
        ("missing resistor", "Xr", "* Xr", False),
    ):
        text = netlist.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{old!r} must be in the netlist once"
        changed = folder / f"{name.replace(' ', '_')}.cir"
        changed.write_text(text.replace(old, new), encoding="utf-8")
        tests[f"filter: {name}"] = lambda changed=changed, match=match: expect(
            lvs(layout, changed, folder, changed.stem), match
        )
    return tests


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--out", type=Path, help="keep the layouts and reports in this directory")
    parser.add_argument("--only", default="", help="run only the tests with this text in the name")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel KLayout runs")
    args = parser.parse_args()
    out = (args.out or Path(tempfile.mkdtemp(prefix="layout_"))).resolve()
    folders = {name: out / name for name in ("rules", "drc", "lvs", "pcells", "filter", "inverter")}
    for folder in folders.values():
        folder.mkdir(parents=True, exist_ok=True)

    with ThreadPoolExecutor(args.jobs) as pool:
        makers = [
            pool.submit(klayout, TESTS / "make_drc_cases.py", folder=folders["drc"]),
            pool.submit(klayout, TESTS / "make_lvs_cases.py", folder=folders["lvs"]),
            pool.submit(klayout, TESTS / "make_pcell_sweep.py", folder=folders["pcells"]),
        ]
        for maker in makers:
            maker.result()
        cases = json.loads((folders["drc"] / "expected.json").read_text(encoding="utf-8"))
        tests = {
            **rule_tests(folders["rules"], cases),
            **drc_tests(folders["drc"], cases),
            **lvs_tests(folders["lvs"]),
            **pcell_tests(folders["pcells"]),
            **filter_tests(folders["filter"]),
            **inverter_tests(folders["inverter"]),
        }
        tests = {name: test for name, test in tests.items() if args.only in name}
        if not tests:
            parser.error(f"no test has {args.only!r} in its name")

        def run(test):
            try:
                return test()
            except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
                return str(error)

        results = dict(zip(tests, pool.map(run, tests.values()), strict=True))

    for name, message in results.items():
        print(f"FAIL  {name}: {message}" if message else f"PASS  {name}")
    failures = sum(bool(message) for message in results.values())
    print(f"{len(results) - failures} of {len(results)} passed. Files: {out}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
