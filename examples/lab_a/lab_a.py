#!/usr/bin/env python3
"""Lab A: simulate a FreeGaN transistor, and extract its parameters.

Each analysis runs ngspice on one model card, and compares the result with the published curves:

  transfer   plot the drain current against the gate voltage
  threshold  extract the threshold voltage in four ways, and the subthreshold swing
  output     plot the drain current against the drain voltage, and extract the on-resistance

The netlists and the plots go to build/lab_a/. docs/labs/lab_a.md is the text of the lab.
"""

import argparse
import csv
import subprocess
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
WIDTH = 1e-3  # Simulate a 1 mm wide transistor. Then 1 mA is 1 mA/mm, the unit of the papers.
VDS = 0.5  # Drain voltage of the published transfer curves, in V.
CONSTANT_CURRENT = 0.01  # In mA/mm. The gate voltage at this current is one threshold voltage.
# The published device of each card, and the gate voltages of its output curves.
DEVICES = {
    "hemt_e": ("yuan2022_e", [1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]),
    "hemt_d": ("yuan2022_d", [-1, -0.5, 0, 0.5, 1]),
}


def published(name, device, x):
    """Return the curves of one device at 25 °C as {gate or drain voltage: array of (x, current)}."""
    fixed = "vds_V" if x == "vgs_V" else "vgs_V"
    curves = {}
    with open(REPO / "data" / "curves" / name, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["device_id"] == device and float(row["temp_C"]) == 25:
                point = float(row[x]), float(row["id_A_per_m"])  # 1 A/m is 1 mA/mm.
                curves.setdefault(float(row[fixed]), []).append(point)
    return {key: np.array(sorted(points)) for key, points in curves.items()}


def simulate(args, name, sweep, gate_voltages=(None,)):
    """Sweep one voltage. Return an array: the voltage, then one current for each transistor."""
    lines = [f"* Lab A: {name} curves of {args.device}", f".include {args.card.resolve()}"]
    currents = []
    for i, vgs in enumerate(gate_voltages):
        if vgs is None:  # Sweep the gate.
            lines += ["Vsweep g0 0 0", f"Vd{i} d{i} 0 {VDS}"]
        else:  # Sweep the drain. Vd is a 0 V source that measures the current.
            lines += [f"Vg{i} g{i} 0 {vgs}", f"Vd{i} d{i} sweep 0"]
        lines.append(f"X{i} d{i} g{i} 0 0 {args.device} w={WIDTH}")
        currents.append(f"i(Vd{i})")
    if gate_voltages[0] is not None:
        lines.append("Vsweep sweep 0 0")
    table = args.out / f"{name}_{args.device}.txt"
    lines += [
        f".options temp={args.temp:g} reltol=1e-4 method=gear",
        ".control",
        f"pre_osdi {args.model.resolve()}",
        "set wr_singlescale",
        f"dc Vsweep {sweep}",
        f"wrdata {table.resolve()} {' '.join(currents)}",
        ".endc",
        ".end",
    ]
    netlist = table.with_suffix(".cir")
    netlist.write_text("\n".join(lines) + "\n", encoding="utf-8")
    table.unlink(missing_ok=True)
    run = subprocess.run(["ngspice", "-b", netlist], capture_output=True, text=True)
    if not table.exists():
        raise SystemExit(f"ngspice failed on {netlist}:\n{run.stdout}{run.stderr}")
    rows = np.loadtxt(table)
    rows[:, 1:] *= -1e3  # A to mA. SPICE counts current into the plus node of a source.
    return rows


def steepest_line(curve, window=0.6):
    """Fit lines to all parts of the curve that are this wide, in volts.

    Return where the steepest line meets zero current.
    """
    best_slope, crossing = 0, np.nan
    for start in curve[:, 0]:
        part = curve[(curve[:, 0] >= start) & (curve[:, 0] <= start + window)]
        if len(part) < 4 or np.ptp(part[:, 0]) < 0.75 * window:
            continue
        slope, offset = np.polyfit(part[:, 0], part[:, 1], 1)
        if slope > best_slope:
            best_slope, crossing = slope, -offset / slope
    return crossing


def swing(curve):
    """Return the gate voltage for 10 times more current, in mV, from 0.001 to 0.1 mA/mm."""
    part = curve[(curve[:, 1] > 1e-3) & (curve[:, 1] < 0.1)]
    return 1000 / np.polyfit(part[:, 0], np.log10(part[:, 1]), 1)[0]


def gate_voltage_at(curve, current):
    """Return the gate voltage where the curve first reaches this current."""
    i = np.argmax(curve[:, 1] >= current)
    (v0, i0), (v1, i1) = curve[i - 1], curve[i]
    # The current is exponential here, so interpolate its logarithm.
    return v0 + (v1 - v0) * np.log(current / i0) / np.log(i1 / i0)


def transfer_curves(args):
    """Return the published and the simulated transfer curve."""
    paper = published("dc_transfer.csv", DEVICES[args.device][0], "vgs_V")[VDS]
    low, high = np.floor(paper[0, 0] * 10) / 10, np.ceil(paper[-1, 0] * 10) / 10
    return paper, simulate(args, "transfer", f"{low:g} {high:g} 0.02")


def save(args, figure, name):
    figure.suptitle(
        f"{args.card.stem}: circles = paper at 25 °C, lines = model at {args.temp:g} °C"
    )
    figure.tight_layout()
    path = args.out / f"{name}_{args.device}.png"
    figure.savefig(path, dpi=110)
    print(f"Plot: {path}")


def transfer(args):
    paper, model = transfer_curves(args)
    figure, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, scale in zip(axes, ("linear", "log"), strict=True):
        ax.plot(*paper.T, "o", ms=4, mfc="none", color="#1f5fa8")
        ax.plot(model[:, 0], np.abs(model[:, 1]), color="#c0392b")
        ax.set_yscale(scale)
        ax.set_xlabel("Gate voltage (V)")
        ax.set_ylabel("Drain current (mA/mm)")
        ax.grid(alpha=0.3)
    save(args, figure, "transfer")


def threshold(args):
    curves = transfer_curves(args)
    rows = [
        ("Steepest line", "V", steepest_line),
        ("Steepest line, minus half of VDS", "V", lambda c: steepest_line(c) - VDS / 2),
        ("Constant current, 0.01 mA/mm", "V", lambda c: gate_voltage_at(c, CONSTANT_CURRENT)),
        ("Constant current, 1 mA/mm", "V", lambda c: gate_voltage_at(c, 1)),
        ("Subthreshold swing", "mV/dec", swing),
    ]
    print(f"Paper at 25 °C, model at {args.temp:g} °C")
    print(f"{'':34}{'paper':>8}{'model':>8}")
    for name, unit, extract in rows:
        paper, model = (extract(curve) for curve in curves)
        digits = 2 if unit == "V" else 0
        print(f"{name:34}{paper:8.{digits}f}{model:8.{digits}f} {unit}")


def output(args):
    device, gate_voltages = DEVICES[args.device]
    paper = published("dc_output.csv", device, "vds_V")
    model = simulate(args, "output", "0 5 0.02", gate_voltages)
    figure, ax = plt.subplots(figsize=(6, 4.5))
    errors = []
    for i, vgs in enumerate(gate_voltages, start=1):
        x, y = paper[vgs].T
        ax.plot(x, y, "o", ms=4, mfc="none", color="#1f5fa8")
        ax.plot(model[:, 0], model[:, i], color="#c0392b")
        ax.annotate(f"{vgs:g} V", (model[-1, 0], model[-1, i]), color="#c0392b")
        errors.append(np.interp(x, model[:, 0], model[:, i]) - y)
    ax.set_xlabel("Drain voltage (V)")
    ax.set_ylabel("Drain current (mA/mm)")
    ax.grid(alpha=0.3)
    save(args, figure, "output")

    # The on-resistance comes from the slope at a low drain voltage, at the highest gate voltage.
    # A line with an offset ignores the gate current, which also flows through the drain.
    print(f"On-resistance at VGS = {vgs:g} V")
    for name, temp, curve in (("Paper", 25, paper[vgs]), ("Model", args.temp, model[:, [0, -1]])):
        x, y = curve[(curve[:, 0] > 0.09) & (curve[:, 0] < 0.51)].T
        print(f"  {name} at {temp:g} °C: {1000 / np.polyfit(x, y, 1)[0]:.1f} ohm*mm")
    if args.temp == 25:
        largest = max(curve[:, 1].max() for curve in paper.values())
        error = np.sqrt(np.mean(np.concatenate(errors) ** 2)) / largest
        print(f"RMS error of the model: {100 * error:.1f} % of the largest current")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("analysis", choices=("transfer", "threshold", "output"))
    parser.add_argument("device", choices=DEVICES)
    parser.add_argument("--card", type=Path, help="another model card for the same device")
    parser.add_argument("--temp", type=float, default=25, help="temperature in degrees C")
    parser.add_argument("--model", type=Path, default=REPO / "build" / "mvsg" / "mvsg.osdi")
    parser.add_argument("--out", type=Path, default=Path("build/lab_a"))
    args = parser.parse_args()
    args.card = args.card or REPO / "models" / "cards" / "ngspice" / f"{args.device}.lib"
    if not args.model.exists():
        parser.error(f"{args.model} does not exist. First run models/mvsg/build.sh build/mvsg")
    if not args.card.exists():
        parser.error(f"{args.card} does not exist")
    args.out.mkdir(parents=True, exist_ok=True)
    {"transfer": transfer, "threshold": threshold, "output": output}[args.analysis](args)


if __name__ == "__main__":
    main()
