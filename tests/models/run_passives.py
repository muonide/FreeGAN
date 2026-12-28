#!/usr/bin/env python3
"""Test the cards of the resistor and the capacitor in ngspice and Xyce.

- Values: the resistance at three temperatures, and all the capacitances, agree with the values
  in params/ within 0.5 %. So a change in params/ without a change in the cards fails.
- Limits: ngspice prints a warning above the limit, and none below it.

Run it in the tool container.
"""

import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
CARDS = REPO / "models" / "cards"
EPS0 = 8.8542e-12
CONTACT = 2e-6  # The length of each contact of the resistor in the Pcell.
FREQUENCY = 1e6
RESISTORS = ((5e-6, 50e-6), (2e-6, 200e-6), (20e-6, 10e-6))
CAPACITORS = ((20e-6, 20e-6), (57.5e-6, 58e-6), (5e-6, 100e-6))


def parameters():
    names = ("logic_hemt.yaml", "metal_stack.yaml", "passives.yaml")
    items = [i for n in names for i in yaml.safe_load((REPO / "params" / n).read_text("utf-8"))]
    return {item["name"]: item["value"] for item in items}


def simulate(simulator, lines, folder):
    """Run a netlist and return the text of the program and the current of Vtest, if any."""
    deck = folder / f"{simulator}.cir"
    text = ["* passives", f".include {CARDS / simulator}/passives.lib", *lines]
    if simulator == "ngspice":
        text += [".option warn=1", ".control", "op", "run"]
        text += ["print real(i(Vtest)) imag(i(Vtest))", ".endc"]
        command = ["ngspice", "-b", deck]
    else:
        text += [".print ac format=csv ir(Vtest) ii(Vtest)"]
        command = ["Xyce", deck]
    deck.write_text("\n".join([*text, ".end", ""]), encoding="utf-8")
    run = subprocess.run(command, capture_output=True, text=True, timeout=120, cwd=folder)
    output = run.stdout + run.stderr
    if simulator == "ngspice":
        numbers = re.findall(r"(?:real|imag)\(i\(vtest\)\) = (\S+)", output, re.IGNORECASE)
    else:
        rows = sorted(folder.glob("xyce.cir*.csv"))
        numbers = rows[0].read_text("utf-8").splitlines()[1].split(",")[-2:] if rows else []
    if len(numbers) != 2:
        raise RuntimeError(f"{simulator} failed:\n{output}")
    return output, complex(*map(float, numbers))


def admittance(simulator, nodes, device, celsius):
    """Return the admittance between the first node and the ground, at the test frequency."""
    lines = ["Vtest x 0 ac 1", f"X1 {nodes} {device}"]
    lines += [f".options {'device ' if simulator == 'xyce' else ''}temp={celsius}"]
    lines += [f".ac lin 1 {FREQUENCY} {FREQUENCY}"]
    with tempfile.TemporaryDirectory() as folder:
        # A current that flows out of a source is negative in SPICE.
        return -simulate(simulator, lines, Path(folder))[1]


def warns(device, volts):
    lines = [f"Vtest x 0 {volts} ac 1", f"X1 x 0 0 {device}", ".ac lin 1 1e6 1e6"]
    with tempfile.TemporaryDirectory() as folder:
        return "voltage_limit" in simulate("ngspice", lines, Path(folder))[0]


def main():
    p = parameters()
    substrate = EPS0 * p["stack.eps_gan"] / (p["stack.gan"] * 1e-6)
    plate = EPS0 / (
        p["stack.oxide1"] * 1e-6 / p["stack.eps_oxide"] + p["stack.gan"] * 1e-6 / p["stack.eps_gan"]
    )
    failures = 0

    def report(name, passed, note=""):
        nonlocal failures
        failures += not passed
        print(f"{'PASS' if passed else 'FAIL'}  {name}{note}", flush=True)

    def compare(name, value, expected):
        passed = math.isclose(value, expected, rel_tol=0.005)
        report(name, passed, f": {value:.4g}, expected {expected:.4g}")

    for simulator in ("ngspice", "xyce"):
        for w, l in RESISTORS:  # noqa: E741
            device = f"res_2deg w={w:g} l={l:g}"
            for celsius in (-40, 25, 150):
                rsh = p["access.rsh"] * ((celsius + 273.15) / 298.15) ** p["res_2deg.exponent"]
                expected = rsh * l / w + 2 * p["access.rc"] * 1e-3 / w
                found = 1 / admittance(simulator, "x 0 0", device, celsius).real
                compare(f"{simulator}: {device} at {celsius} C, ohm", found, expected)
            # Both ends together have the whole capacitance to the substrate.
            found = admittance(simulator, "x x 0", device, 25).imag / (2 * math.pi * FREQUENCY)
            expected = substrate * w * (l + 2 * CONTACT)
            compare(f"{simulator}: {device}, substrate, F", found, expected)
        for w, l in CAPACITORS:  # noqa: E741
            device = f"cap_mim w={w:g} l={l:g}"
            for nodes, title, expected in (
                ("x 0 0", "plates", p["cap_mim.density"] * 1e-3 * w * l),
                ("0 x x", "plates, other direction", p["cap_mim.density"] * 1e-3 * w * l),
                ("x x 0", "substrate", plate * (w + 4e-6) * (l + 2e-6)),
            ):
                found = admittance(simulator, nodes, device, 25).imag / (2 * math.pi * FREQUENCY)
                compare(f"{simulator}: {device}, {title}, F", found, expected)

    limit = p["res_2deg.field_max"] * 50
    for device, volts in (("res_2deg l=50u", limit), ("cap_mim", p["cap_mim.v_max"])):
        report(f"{device}: no warning below {volts:g} V", not warns(device, 0.98 * volts))
        report(f"{device}: warning above {volts:g} V", warns(device, 1.02 * volts))
    print(f"{failures} failure(s)" if failures else "The cards agree with the parameters")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
