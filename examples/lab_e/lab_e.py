#!/usr/bin/env python3
"""Lab E: control a boost converter with your own logic.

  logic      simulate the control logic alone, and measure its output signal
  converter  simulate one period of the converter in the steady state, with the losses
  start      simulate the start, or the loss of the load, with a simple switch

logic and converter use the netlist of the control logic that --control names. The plots go to
build/lab_e/. docs/labs/lab_e.md is the text of the lab.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "examples" / "boost"))
import simulate as boost  # noqa: E402

CELLS = REPO / "libs" / "stdcell" / "freegan_stdcell.cir"
CLOCK = boost.PERIOD / 2  # ns
STOP_TIME, END = 5000, 7000  # ns, when stop goes high in the test of the logic, and its end
BLUE, GREEN, RED = "#1f5fa8", "#1e8449", "#c0392b"


def add_wires(text):
    """Add 15 fF to each net in each cell. The wires of the finished chip have about this value."""
    lines, nets = [], set()
    for line in text.splitlines():
        if line.startswith(".subckt"):
            nets = set()
        elif line.startswith("X"):
            nets |= set(line.split()[1:4]) - {"vdd", "gnd"}
        elif line.startswith(".ends"):
            lines += [f"Cw{i} {net} sub 15f" for i, net in enumerate(sorted(nets))]
        lines.append(line)
    return "\n".join(lines) + "\n"


def control(args):
    """Return the netlist of the control logic with the cells, and the name of the flip-flop."""
    if not args.control.exists():
        raise SystemExit(f"{args.control} does not exist. First copy the template.")
    text = args.control.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if not line.startswith("*")]
    if any("???" in line for line in lines):
        raise SystemExit(f"{args.control} still has a ???. Replace each one with a net name.")
    flip_flop = re.search(r"^\s*(X\w*) .* dff_x1\s*$", text, re.MULTILINE | re.IGNORECASE)
    if not flip_flop:
        raise SystemExit(f"{args.control} has no flip-flop dff_x1.")
    # ngspice reads the name gnd as node 0, also in a subcircuit. Another name keeps the wire.
    text = re.sub(r"\bgnd\b", "vss", add_wires(CELLS.read_text(encoding="utf-8")) + text)
    return text, f"Xcontrol.{flip_flop[1]}"


def ngspice(args, name, deck):
    """Store the netlist, simulate it, and return the output table."""
    path, table = args.out / f"{name}.cir", args.out / f"{name}.txt"
    path.write_text(deck + "\n", encoding="utf-8")
    table.unlink(missing_ok=True)
    run = subprocess.run(["ngspice", "-b", path], capture_output=True, text=True)
    if not table.exists():
        raise SystemExit(f"ngspice failed on {path}:\n{run.stdout[-1500:]}{run.stderr[-1500:]}")
    return np.loadtxt(table)


def save(args, figure, name):
    figure.tight_layout()
    path = args.out / f"{name}.png"
    figure.savefig(path, dpi=110)
    plt.close(figure)
    print(f"Plot: {path}")


def state(flip_flop, q):
    """Return the line that starts the flip-flop with this value of q."""
    high, low = (boost.VDD, 0) if q else (0, boost.VDD)
    return f".ic V(Xcontrol.q)={high} V({flip_flop}.q2)={low} V({flip_flop}.m2)={high}"


def test_logic(args, duty, q=1):
    """Return (time in ns, clock, pwm) of the control logic, without the converter."""
    text, flip_flop = control(args)
    high, table = boost.VDD, args.out / "logic.txt"
    lines = [
        "* Lab E: logic",
        f".lib {boost.CARDS}/ngspice/corners.lib tt",
        text,
        f"Vdd vdd 0 {high}",
        f"Vclk clk 0 PULSE(0 {high} {boost.FIRST}n 5n 5n {CLOCK * duty - 5}n {CLOCK}n)",
        f"Vstop stop 0 PWL(0 0 {STOP_TIME}n 0 {STOP_TIME + 5}n {high})",
        "Xcontrol clk stop pwm vdd 0 0 control",
        "Cload pwm 0 0.1p",
        state(flip_flop, q),
        ".options temp=25 method=gear reltol=1e-4",
        ".control",
        f"pre_osdi {args.model.resolve()}",
        "set wr_singlescale",
        "STEP",
        f"wrdata {table.resolve()} v(clk) v(pwm)",
        ".endc",
        ".end",
    ]
    # The model sometimes stops ngspice at an edge. Other time steps then help.
    for step in (5, 4, 7, 3):
        deck = "\n".join(lines).replace("STEP", f"tran 0.1n {END}n 0 {step}n")
        rows = ngspice(args, "logic", deck)
        if rows[-1, 0] > 0.999e-9 * END:
            return 1e9 * rows[:, 0], rows[:, 1], rows[:, 2]
    raise SystemExit(f"ngspice stopped early. Look at the circuit in {args.control}.")


def describe(time, signal, start, stop):
    """Return (frequency in MHz, part of the time that the signal is high)."""
    grid = np.arange(start, stop, 0.5)
    high = np.interp(grid, time, signal) > boost.VDD / 2
    edges = grid[1:][high[1:] & ~high[:-1]]
    frequency = 1000 / np.mean(np.diff(edges)) if len(edges) > 1 else 0.0
    return frequency, high.mean()


def logic(args):
    time, clock, pwm = test_logic(args, args.clock_duty / 100)
    figure, axes = plt.subplots(2, 1, figsize=(8, 4), sharex=True)
    for ax, name, signal, color in zip(
        axes, ("clk", "pwm"), (clock, pwm), (GREEN, BLUE), strict=True
    ):
        ax.plot(time / 1000, signal, color=color)
        ax.axvline(STOP_TIME / 1000, color="gray", ls="--", lw=1)
        ax.set_ylabel(f"{name} (V)")
        ax.grid(alpha=0.3)
    axes[0].set_title(f"stop goes high at {STOP_TIME / 1000:g} µs")
    axes[1].set_xlabel("Time (µs)")
    save(args, figure, "logic")
    print(f"{'':22}{'frequency':>12}{'high for':>10}")
    window = (1000 + boost.FIRST, STOP_TIME - 1000 + boost.FIRST)
    for name, signal in (("clk", clock), ("pwm", pwm)):
        frequency, high = describe(time, signal, *window)
        print(f"{name:22}{frequency:8.2f} MHz{100 * high:8.0f} %")
    frequency, high = describe(time, pwm, STOP_TIME + 100, time[-1])
    print(f"{'pwm while stop is high':22}{frequency:8.2f} MHz{100 * high:8.0f} %")


def start_state(args):
    """Return the state of the flip-flop from which the first clock edge turns the switch on."""
    time, _, pwm = test_logic(args, 0.5)
    frequency, high = describe(time, pwm, boost.FIRST + 1000, STOP_TIME - 900)
    if abs(frequency - 1) > 0.02 or abs(high - 0.5) > 0.05:
        raise SystemExit(
            "pwm must have 1 MHz, and be high for half of the time. Go back to step 2."
        )
    return state(control(args)[1], np.interp(boost.FIRST + CLOCK / 2, time, pwm) > boost.VDD / 2)


def converter(args):
    case = boost.Case(vin=args.input / boost.VIN)
    first = start_state(args)
    waves, distance = boost.steady_state(
        "ngspice", args.model.parent, case, control=control(args)[0], state=first
    )
    found = boost.measure(waves, distance, case)

    # Draw the period two times.
    inside = (waves["time"] >= boost.START) & (waves["time"] <= boost.START + boost.PERIOD)
    time = waves["time"][inside] - boost.FIRST - boost.PERIOD
    time = np.concatenate([time, time + boost.PERIOD]) / 1000
    figure, axes = plt.subplots(3, 1, figsize=(8, 6.5), sharex=True)
    panels = (
        ("gate", 1, "Gate (V)", BLUE), ("switch", 1, "Switch node (V)", RED),
        ("i_coil", 1000, "Inductor current (mA)", GREEN),
    )  # fmt: skip
    # Leave out 25 ns after each edge, where short spikes charge the capacitance of the winding.
    edge = (1000 * time) % (boost.PERIOD / 2) < 25
    for ax, (name, factor, label, color) in zip(axes, panels, strict=True):
        values = np.tile(factor * waves[name][inside], 2)
        ax.plot(time, np.where(edge, np.nan, values) if name == "i_coil" else values, color=color)
        ax.set_ylabel(label)
        ax.set_ylim(bottom=min(0, ax.get_ylim()[0]))
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("Time (µs)")
    save(args, figure, "converter")

    print(f"Output voltage             {found['vout_V']:7.1f} V")
    print(f"Mean inductor current      {found['coil_mean_mA']:7.1f} mA")
    print(f"Highest inductor current   {found['coil_peak_mA']:7.1f} mA")
    print(f"Highest drain voltage      {found['drain_max_V']:7.1f} V")
    print(f"Power to the load          {found['out_mW']:7.0f} mW")
    if not args.losses:
        return
    parts = {
        "Logic": "logic_5V_mW", "Gate driver": "driver_6V5_mW", "Switch, at the edges":
        "switching_mW", "Switch, while it is on": "conduction_mW", "Rectifier": "rectifier_mW",
        "Winding of the inductor": "winding_mW",
    }  # fmt: skip
    print("Losses")
    for name, key in parts.items():
        print(f"  {name:25}{found[key]:7.0f} mW")
    print(f"  {'Sum':25}{sum(found[key] for key in parts.values()):7.0f} mW")
    print(f"Efficiency                 {found['efficiency_%']:7.1f} %")


def start(args):
    """Simulate hundreds of periods. A simple switch replaces the chip, so this takes seconds."""
    load = 1e7 if args.no_load else boost.LOAD
    # Without --no-load, the input rises from 0 V. With it, the converter already runs.
    vin = f"{boost.VIN}" if args.no_load else f"PWL(0 0 {args.ramp}m {boost.VIN})"
    stop = 2300 if args.no_load else max(500, 1000 * args.ramp + 500)  # us
    lines = [
        "* Lab E: start",
        *(line for line in boost.power_path(boost.Case(), load, vin) if line[:5] != "Lloop"),
        "Rloop loop vout 1m",
        # The switch has the on-resistance and the largest current of hemt_p
        # with its metal, at 6.5 V and 25 C.
        f"Vpwm pwm 0 PULSE(0 1 0.1u 5n 5n {boost.PERIOD / 2 - 5}n {boost.PERIOD}n)",
        "Bswitch switch 0 I = V(pwm) * 0.24 * tanh(V(switch) / 1.55)",
        "Cswitch switch 0 1.5p",
        f".ic V(vout)={47.3 if args.no_load else 0}",
        ".options method=gear reltol=1e-3",
        ".control",
        "set wr_singlescale",
        "save i(Vcoil) v(vout)",
        f"tran 50n {stop}u 0 50n",
        f"wrdata {(args.out / 'start.txt').resolve()} i(Vcoil) v(vout)",
        ".endc",
        ".end",
    ]
    time, coil, vout = ngspice(args, "start", "\n".join(lines)).T
    time, coil = 1e6 * time, 1e3 * coil

    # Read the current at the end of each on time. At the edges, short spikes charge capacitances.
    ends = np.arange(0.1 + boost.PERIOD / 2000 - 0.01, time[-1], boost.PERIOD / 1000)
    peaks = np.interp(ends, time, coil)

    figure, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True)
    axes[0].plot(time, vout, color=RED)
    axes[0].set_ylabel("Output voltage (V)")
    axes[1].plot(ends, peaks, color=GREEN)
    axes[1].axhline(50, color="gray", ls="--", lw=1)
    axes[1].set_ylabel("Peak inductor current (mA)")
    axes[1].set_xlabel("Time (µs)")
    for ax in axes:
        ax.grid(alpha=0.3)
    save(args, figure, "start")
    print(f"Highest inductor current   {peaks.max():6.0f} mA")
    print(f"Highest output voltage     {vout.max():6.1f} V")
    if vout.max() > 80:
        print(f"Above 80 V after           {time[np.argmax(vout > 80)] / 1000:6.1f} ms")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("analysis", choices=("logic", "converter", "start"))
    parser.add_argument("--control", type=Path, default=Path("build/lab_e/control.cir"))
    parser.add_argument("--clock-duty", type=float, default=50, help="for logic, in %%")
    parser.add_argument("--input", type=float, default=24, help="for converter: input voltage in V")
    parser.add_argument("--losses", action="store_true", help="for converter: print the losses")
    parser.add_argument("--ramp", type=float, default=2, help="for start: rise of the input, in ms")
    parser.add_argument("--no-load", action="store_true", help="for start: remove the load")
    parser.add_argument("--model", type=Path, default=REPO / "build" / "mvsg" / "mvsg.osdi")
    parser.add_argument("--out", type=Path, default=Path("build/lab_e"))
    args = parser.parse_args()
    if not args.model.exists():
        parser.error(f"{args.model} does not exist. First run models/mvsg/build.sh build/mvsg")
    os.environ["OMP_NUM_THREADS"] = "1"
    args.out.mkdir(parents=True, exist_ok=True)
    {"logic": logic, "converter": converter, "start": start}[args.analysis](args)


if __name__ == "__main__":
    main()
