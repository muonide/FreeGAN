#!/usr/bin/env python3
"""Lab C: study the NOR gate and the NAND gate of FreeGAN, and connect gates to a circuit.

  table    simulate a cell for all values of its inputs, and print the output and the power
  margins  sweep each input of a gate, and extract the levels and the noise margins
  ring     connect seven equal gates in a ring, and extract the delay of one gate

The cells come from libs/stdcell/freegan_stdcell.cir, without the capacitance of their wires. The
netlists and the plots go to build/lab_c/. docs/labs/lab_c.md is the text of the lab.
"""

import argparse
import itertools
import re
import subprocess
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CELLS = REPO / "libs" / "stdcell" / "freegan_stdcell.cir"
VDD = 5
STAGES = 7
BLUE, GREEN, RED = "#1f5fa8", "#1e8449", "#c0392b"


def pins(text, cell):
    """Return the inputs and the outputs of a cell. Its last three pins are the supplies."""
    found = re.search(rf"^\.subckt {re.escape(cell)} (.*) vdd gnd sub\s*$", text, re.MULTILINE)
    if not found:
        raise SystemExit(f"There is no line '.subckt {cell} ... vdd gnd sub' in the netlist.")
    names = found[1].split()
    outputs = [name for name in names if name in ("y", "s", "co")]
    return [name for name in names if name not in outputs], outputs


def netlist(args):
    """Return the cells, with the wanted width of the switches in the gate."""
    text = CELLS.read_text(encoding="utf-8")
    if args.netlist:
        if not args.netlist.exists():
            raise SystemExit(f"{args.netlist} does not exist. First copy the template.")
        own = args.netlist.read_text(encoding="utf-8")
        circuit = [line for line in own.splitlines() if not line.startswith("*")]
        if any("???" in line for line in circuit):
            raise SystemExit(f"{args.netlist} still has a ???. Replace each one with a net name.")
        text += own
    if args.switch:
        start = text.index(f".subckt {args.cell} ")
        end = text.index(".ends", start)
        fingers = max(1, round(args.switch / 18))
        gate = re.sub(
            r"hemt_e w=\S+ (.*) nf=\d+", rf"hemt_e w={args.switch:g}u \1 nf={fingers}",
            text[start:end],
        )  # fmt: skip
        text = text[:start] + gate + text[end:]
    return text


def ngspice(args, name, lines, analysis, outputs):
    """Simulate one circuit with one corner of the model cards. Return the output table."""
    table = args.out / f"{name}.txt"
    deck = [
        f"* Lab C: {name}",
        f".lib {REPO}/models/cards/ngspice/corners.lib {args.corner}",
        *lines,
        f"Vdd vdd 0 {VDD}" if "tran" not in analysis else f"Vdd vdd 0 PWL(0 0 1n {VDD})",
        f".options temp={args.temp:g} reltol=1e-4 method=gear",
        ".control",
        f"pre_osdi {args.model.resolve()}",
        "set wr_singlescale",
        analysis,
        f"wrdata {table.resolve()} {outputs}",
        ".endc",
        ".end",
    ]
    path = table.with_suffix(".cir")
    path.write_text("\n".join(deck) + "\n", encoding="utf-8")
    table.unlink(missing_ok=True)
    run = subprocess.run(["ngspice", "-b", path], capture_output=True, text=True)
    if not table.exists():
        raise SystemExit(f"ngspice failed on {path}:\n{run.stdout}{run.stderr}")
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


def table(args):
    """Print the output voltages and the power for each value of the inputs."""
    text = netlist(args)
    inputs, outputs = pins(text, args.cell)
    values = list(itertools.product((0, 1), repeat=len(inputs)))
    # Place one copy of the cell for each value of the inputs. Each has its own supply.
    lines, wanted = [text], []
    for k, levels in enumerate(values):
        lines += [
            f"V{name}{k} {name}{k} 0 {VDD * v}" for name, v in zip(inputs, levels, strict=True)
        ]
        nets = " ".join(f"{name}{k}" for name in (*inputs, *outputs))
        lines += [f"Vs{k} vdd vdd{k} 0", f"X{k} {nets} vdd{k} 0 0 {args.cell}"]
        wanted += [*(f"v({name}{k})" for name in outputs), f"i(Vs{k})"]
    row = np.atleast_2d(ngspice(args, "table", lines, "op", " ".join(wanted)))[0]
    # The first column has the scale of the output file.
    rows = row[-len(wanted):].reshape(len(values), -1)  # fmt: skip
    print("".join(f"{name:>3}" for name in inputs), end="")
    print("".join(f"{name:>9}  " for name in outputs), f"{'power':>7}")
    for levels, found in zip(values, rows, strict=True):
        print("".join(f"{v:>3}" for v in levels), end="")
        print("".join(f"{v:9.2f} V" for v in found[:-1]), f"{1e3 * VDD * found[-1]:8.1f} mW")
    print(f"Average power {1e3 * VDD * rows[:, -1].mean():.1f} mW")


def margins(args):
    """Sweep each input. The other inputs have the level that lets this input control the output."""
    text = netlist(args)
    inputs, _ = pins(text, args.cell)
    side = VDD if args.cell.startswith("nand") else 0
    lines = [text, "Vin in 0 0", f"Vside side 0 {side}"]
    for swept in inputs:
        nets = " ".join("in" if name == swept else "side" for name in inputs)
        lines.append(f"X{swept} {nets} y{swept} vdd 0 0 {args.cell}")
    outputs = " ".join(f"v(y{name})" for name in inputs)
    vin, *curves = ngspice(args, "margins", lines, f"dc Vin 0 {VDD} 0.02", outputs).T

    figure, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.plot([0, VDD], [0, VDD], "--", color="gray", lw=1, label="Output = input")
    results = []
    for name, vout, color in zip(inputs, curves, (RED, BLUE, GREEN), strict=False):
        ax.plot(vin, vout, color=color, label=f"Input {name} changes")
        slope = crossings(vin, np.gradient(vout, vin), -1)
        middle = crossings(vin, vout - vin, 0)[0]
        results.append((vout[-1], middle, slope[0] - vout[-1], vout[0] - slope[-1]))
    ax.set_xlabel("Input voltage (V)")
    ax.set_ylabel("Output voltage (V)")
    ax.legend()
    ax.grid(alpha=0.3)
    save(args, figure, "margins")
    names = ("Output low", "Switching point", "Noise margin, low", "Noise margin, high")
    print(f"{'Input that changes':20}" + "".join(f"{name:>8}" for name in inputs))
    for name, values in zip(names, zip(*results, strict=True), strict=True):
        print(f"{name:20}" + "".join(f"{v:8.2f}" for v in values) + " V")


def ring(args):
    text = netlist(args)
    inputs, _ = pins(text, args.cell)
    side = "vdd" if args.cell.startswith("nand") else "0"
    lines = [text]
    for i in range(STAGES):
        nets = " ".join(f"n{i}" if name == args.input else side for name in inputs)
        lines.append(f"X{i} {nets} n{(i + 1) % STAGES} vdd 0 0 {args.cell}")
    # A short current pulse starts the ring.
    lines.append("Istart 0 n0 PULSE(0 1m 1.1n 10p 10p 50p 1)")
    time, v0 = ngspice(args, "ring", lines, "tran 10p 60n 0 20p", "v(n0)").T
    time *= 1e9
    rising = [t for t in crossings(time, v0, 1.5) if np.interp(t + 0.02, time, v0) > 1.5]
    if len(rising) < 5:
        raise SystemExit("The ring does not oscillate.")
    period = (rising[-1] - rising[-4]) / 3  # The first periods belong to the start.
    print(f"Delay of one gate  {period / STAGES / 2:.3f} ns")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("analysis", choices=("table", "margins", "ring"))
    parser.add_argument("cell", help="name of the cell, for example nor2_x1 or nand2_x1")
    parser.add_argument("--netlist", type=Path, help="a file with your own cell, for the table")
    parser.add_argument("--switch", type=float, help="width of each switch in µm")
    parser.add_argument("--input", default="a", help="for ring: the input that changes, a or b")
    parser.add_argument("--temp", type=float, default=25, help="temperature in degrees C")
    parser.add_argument("--corner", choices=("tt", "ff", "ss", "fs", "sf"), default="tt")
    parser.add_argument("--model", type=Path, default=REPO / "build" / "mvsg" / "mvsg.osdi")
    parser.add_argument("--out", type=Path, default=Path("build/lab_c"))
    args = parser.parse_args()
    if not args.model.exists():
        parser.error(f"{args.model} does not exist. First run models/mvsg/build.sh build/mvsg")
    args.out.mkdir(parents=True, exist_ok=True)
    {"table": table, "margins": margins, "ring": ring}[args.analysis](args)


if __name__ == "__main__":
    main()
