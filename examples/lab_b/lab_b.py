#!/usr/bin/env python3
"""Lab B: study the FreeGAN inverter and the 7-stage ring oscillator.

  loadline  find the output levels from the published transistor curves, without a model
  inverter  simulate the transfer curve, and extract the levels, the gain, and the noise margins
  ring      simulate the ring oscillator, and extract the delay of one stage

The netlists and the plots go to build/lab_b/. docs/labs/lab_b.md is the text of the lab.
"""

import argparse
import csv
import re
import subprocess
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SWITCH_WIDTH = 36  # In um. The load has 12 um, as in the published circuits.
STAGES = 7
BLUE, RED = "#1f5fa8", "#c0392b"


def read(name):
    """Return the rows of one file with published curves."""
    with open(REPO / "data" / "curves" / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def output_curves(device):
    """Return the published output curves at 25 °C as {gate voltage: (VDS, current in mA/mm)}."""
    curves = {}
    for row in read("dc_output.csv"):
        if row["device_id"] == device and float(row["temp_C"]) == 25 and "_out_" in row["curve_id"]:
            point = float(row["vds_V"]), float(row["id_A_per_m"])  # 1 A/m is 1 mA/mm.
            # Some curves start above 0 V, so add the origin.
            curves.setdefault(float(row["vgs_V"]), [(0.0, 0.0)]).append(point)
    return {vgs: np.array(sorted(points)).T for vgs, points in sorted(curves.items())}


def ngspice(args, name, lines, analysis, outputs):
    """Simulate one circuit with one corner of the model cards. Return the output table."""
    table = args.out / f"{name}.txt"
    deck = [
        f"* Lab B: {name}",
        f".lib {REPO}/models/cards/ngspice/corners.lib {args.corner}",
        *lines,
        f".options temp={args.temp:g} reltol=1e-4 method=gear",
        ".control",
        f"pre_osdi {args.model.resolve()}",
        "set wr_singlescale",
        analysis,
        f"wrdata {table.resolve()} {outputs}",
        ".endc",
        ".end",
    ]
    netlist = table.with_suffix(".cir")
    netlist.write_text("\n".join(deck) + "\n", encoding="utf-8")
    table.unlink(missing_ok=True)
    run = subprocess.run(["ngspice", "-b", netlist], capture_output=True, text=True)
    if not table.exists():
        raise SystemExit(f"ngspice failed on {netlist}:\n{run.stdout}{run.stderr}")
    return np.loadtxt(table)


def crossings(x, y, level):
    """Return each x where the curve y(x) crosses the level."""
    y = y - level
    i = np.flatnonzero(y[:-1] * y[1:] < 0)
    return x[i] - y[i] * (x[i + 1] - x[i]) / (y[i + 1] - y[i])


def save(args, figure, name):
    figure.tight_layout()
    path = args.out / f"{name}.png"
    figure.savefig(path, dpi=110)
    print(f"Plot: {path}")


def loadline(args):
    """Draw the current of the switch and of the load against the output voltage."""
    vout = np.linspace(0, args.vdd, 501)
    switch = {  # From mA/mm to mA
        vgs: np.interp(vout, *curve) * SWITCH_WIDTH / 1000
        for vgs, curve in output_curves("yuan2022_e").items()
    }
    # The gate of the load connects to its source, so VGS is 0 V. Its VDS is the rest of the supply.
    load = np.interp(args.vdd - vout, *output_curves("yuan2022_d")[0]) * args.load / 1000

    figure, ax = plt.subplots(figsize=(6, 4.5))
    for vgs, current in switch.items():
        ax.plot(vout, current, color=BLUE, lw=1)
        if current[-1] < 3 * load.max():
            ax.annotate(f"{vgs:g} V", (vout[-1], current[-1]), color=BLUE)
    ax.plot(vout, load, color=RED, lw=2, label=f"Load, {args.load:g} µm")
    ax.plot([], [], color=BLUE, lw=1, label="Switch, for each input voltage")
    ax.set_ylim(0, 3 * load.max())
    ax.set_xlabel("Output voltage (V)")
    ax.set_ylabel("Current (mA)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncols=2)
    ax.grid(alpha=0.3)
    save(args, figure, "loadline")

    low = crossings(vout, switch[5] - load, 0)[0]
    # At the switching point, the input equals the output, so VGS equals VDS for the switch.
    gates = np.array(list(switch))
    diagonal = [np.interp(v, vout, current) for v, current in switch.items()]
    middle = crossings(vout, np.interp(vout, gates, diagonal, left=0) - load, 0)[0]
    print("From the published transistor curves, without a model")
    print(f"Output low        {low:6.2f} V")
    print(f"Switching point   {middle:6.2f} V")


def measure(vin, vout):
    """Return the levels, the switching point, the gain, and the noise margins."""
    slope = np.gradient(vout, vin)
    first, *_, last = crossings(vin, slope, -1)
    return {
        "Output high": (vout[0], "V"),
        "Output low": (vout[-1], "V"),
        "Switching point": (crossings(vin, vout - vin, 0)[0], "V"),
        "Gain": (-slope.min(), ""),
        "Noise margin, low": (first - vout[-1], "V"),
        "Noise margin, high": (vout[0] - last, "V"),
    }


def inverter(args):
    # The same circuit as examples/inverter/inverter.cir, but with a free width of the load.
    lines = [f"Vdd vdd 0 {args.vdd}", "Vin in 0 0"]
    lines += [f"Xswitch out in 0 0 hemt_e w={SWITCH_WIDTH}u nf=2"]
    lines += [f"Xload vdd out out 0 hemt_d w={args.load}u"]
    # The published curve has about this input step. The gain depends on it.
    model = ngspice(args, "inverter", lines, f"dc Vin 0 {args.vdd} 0.05", "v(out)").T
    results = {"model": measure(*model)}

    figure, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.plot(*model, color=RED, label="Model")
    if (args.vdd, args.load, args.temp) == (5, 12, 25):
        rows = [r for r in read("circuit_transfer.csv") if r["curve_id"] == "yuan2022_inverter_25C"]
        paper = np.array([(float(r["vin_V"]), float(r["vout_V"])) for r in rows]).T
        results = {"paper": measure(model[0], np.interp(model[0], *paper)), **results}
        ax.plot(*paper, "o", ms=4, mfc="none", color=BLUE, label="Paper")
    ax.plot([0, args.vdd], [0, args.vdd], "--", color="gray", lw=1, label="Output = input")
    ax.set_xlabel("Input voltage (V)")
    ax.set_ylabel("Output voltage (V)")
    ax.legend()
    ax.grid(alpha=0.3)
    save(args, figure, "inverter")

    print(f"{'':20}" + "".join(f"{name:>8}" for name in results))
    for name, (_, unit) in results["model"].items():
        digits = 2 if unit else 0
        values = "".join(f"{result[name][0]:8.{digits}f}" for result in results.values())
        print(f"{name:20}{values} {unit}".rstrip())


def ring(args):
    text = (REPO / "examples/ring_oscillator/ring_typical.cir").read_text(encoding="utf-8")
    if args.wires == "no":
        text = re.sub(r"^C\d+ .*\n", "", text, flags=re.MULTILINE)
    # The order of the pins is SUB, gnd, n0 to n6, and vdd.
    nodes = " ".join(["0", "0", *(f"n{i}" for i in range(STAGES)), "vdd"])
    lines = [text, f"X1 {nodes} ring_oscillator", f"Vdd vdd 0 PWL(0 0 1n {args.vdd})"]
    # A short current pulse starts the ring.
    lines.append("Istart 0 n0 PULSE(0 1m 1.1n 10p 10p 50p 1)")
    time, v0, v1 = ngspice(args, "ring", lines, "tran 10p 60n 0 20p", "v(n0) v(n1)").T
    time *= 1e9
    rising = [t for t in crossings(time, v0, 1.5) if np.interp(t + 0.02, time, v0) > 1.5]
    if len(rising) < 5:
        raise SystemExit("The ring does not oscillate.")
    period = (rising[-1] - rising[-4]) / 3  # The first periods belong to the start.

    figure, ax = plt.subplots(figsize=(7, 3.5))
    start = rising[-4]
    for voltage, color, name in ((v0, RED, "n0"), (v1, BLUE, "n1")):
        ax.plot(time - start, voltage, color=color, label=name)
    ax.set_xlim(0, 2 * period)
    ax.set_xlabel("Time (ns)")
    ax.set_ylabel("Voltage (V)")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)
    save(args, figure, "ring")
    print(f"Period              {period:.2f} ns")
    print(f"Delay of one stage  {period / STAGES / 2:.3f} ns")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("analysis", choices=("loadline", "inverter", "ring"))
    parser.add_argument(
        "--load", type=float, default=12, help="width of the load in µm, not for the ring"
    )
    parser.add_argument("--wires", choices=("yes", "no"), default="yes", help="for the ring")
    parser.add_argument("--vdd", type=float, default=5, help="supply voltage in V")
    parser.add_argument("--temp", type=float, default=25, help="temperature in degrees C")
    parser.add_argument("--corner", choices=("tt", "ff", "ss", "fs", "sf"), default="tt")
    parser.add_argument("--model", type=Path, default=REPO / "build" / "mvsg" / "mvsg.osdi")
    parser.add_argument("--out", type=Path, default=Path("build/lab_b"))
    args = parser.parse_args()
    if not args.model.exists():
        parser.error(f"{args.model} does not exist. First run models/mvsg/build.sh build/mvsg")
    args.out.mkdir(parents=True, exist_ok=True)
    {"loadline": loadline, "inverter": inverter, "ring": ring}[args.analysis](args)


if __name__ == "__main__":
    main()
