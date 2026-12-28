#!/usr/bin/env python3
"""Lab D: study the gate driver, and the energy that the 100 V transistor loses when it switches.

  edges   switch 50 V and 50 mA, and extract the delays and the power of the driver
  energy  do the same, and extract the energy that each edge turns into heat
  hold    raise the drain by 50 V in 1 ns while the driver holds the transistor off
  supply  look at the gate while the input is low, with or without the 5 V supply

The driver is the one in libs/power/, with two sizes and a supply that you can change. The plots go
to build/lab_d/. docs/labs/lab_d.md is the text of the lab.
"""

import argparse
import os
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "libs" / "power"))
from simulate import OFF_EDGE, Case, hold_test, measure, pulse_test, run  # noqa: E402

ON, OFF = 400, 500  # ns, when the input of the driver starts to change
EDGE = 40  # ns, longer than each edge
BLUE, GREEN, RED = "#1f5fa8", "#1e8449", "#c0392b"
SLOWEST = Case("ss", 150, 0.95, 0.48)  # Slow chip, hot, low supplies, high threshold voltage


def driver(args):
    """Return the netlist of the driver. Its first stage is the logic inverter inv_x1."""
    return "\n".join([
        ".subckt gate_driver in out vdd vdr vss sub",
        "Xswitch1 n1 in vss sub hemt_e w=18u nf=1",
        "Xload1 vdd n1 n1 sub hemt_d w=6u nf=1",
        f"Xswitch2 out n1 vss sub hemt_e w={args.switch:g}u nf={max(1, round(args.switch / 18))}",
        f"Xload2 vdr out out sub hemt_d w={args.load:g}u nf={max(1, round(args.load / 18))}",
        ".ends",
    ])  # fmt: skip


def simulate(args, name, lines):
    """Simulate, and store the netlist. The columns are listed in libs/power/simulate.py."""
    netlist = "\n".join(line.replace("NAME", "ngspice") for line in lines)
    (args.out / f"{name}.cir").write_text(f"* Lab D: {name}\n{netlist}\n", encoding="utf-8")
    return run("ngspice", args.model.parent, lines, args.case)


def pulses(args):
    return simulate(args, args.analysis, pulse_test(args.case, driver(args), args.supply))


def show(rows):
    for name, value, unit in rows:
        text = f"{value:8.2f} {unit}" if np.isfinite(value) else "    does not switch"
        print(f"{name:32}{text}")


def draw(args, name, columns, panels, starts):
    """Draw each panel (label, curves) for each start time."""
    figure, axes = plt.subplots(
        len(panels), len(starts), figsize=(9, 2.6 * len(panels)), sharex="col", sharey="row",
        squeeze=False,
    )  # fmt: skip
    for column, (start, title) in zip(axes.T, starts, strict=True):
        column[0].set_title(title)
        column[-1].set_xlabel("Time (ns)")
        for ax, (label, curves) in zip(column, panels, strict=True):
            for text, values, color in curves:
                ax.plot(columns[0] - start, values, color=color, label=text)
            ax.set_xlim(-2, args.span)
            ax.grid(alpha=0.3)
            if ax in axes[:, 0]:
                ax.set_ylabel(label)
                ax.legend(loc="best")
    figure.tight_layout()
    path = args.out / f"{name}.png"
    figure.savefig(path, dpi=110)
    plt.close(figure)
    print(f"Plot: {path}")


def edges(args):
    columns = pulses(args)
    _, inside, _, out, drain, vss, *_ = columns
    found = measure(columns)
    panels = [
        ("Voltage (V)", [("Input", inside, GREEN), ("Gate", out - vss, BLUE)]),
        ("Drain voltage (V)", [("Drain", drain - vss, RED)]),
    ]
    draw(args, "edges", columns, panels, [(ON, "Turn-on"), (OFF, "Turn-off")])
    show([
        ("Delay to turn on", found["delay_on_ns"], "ns"),
        ("Delay to turn off", found["delay_off_ns"], "ns"),
        ("Fall time of the drain", found["fall_ns"], "ns"),
        ("Drain voltage when on", found["drain_on_V"], "V"),
        ("Highest gate voltage", found["gate_max_V"], "V"),
        ("Power of the driver, off", found["power_off_mW"], "mW"),
        ("Power of the driver, on", found["power_on_mW"], "mW"),
    ])  # fmt: skip


def energy(args):
    columns = pulses(args)
    time, _, _, out, drain, vss, *_, current = columns
    power = (drain - vss) * current  # W

    def integral(start, stop):
        """Return the energy in nJ."""
        part = (time >= start) & (time <= stop)
        return float(np.trapezoid(power[part], time[part]))

    panels = [
        ("Drain voltage (V)", [("Drain", drain - vss, RED)]),
        ("Current (mA)", [("Drain", 1e3 * current, BLUE)]),
        ("Power (W)", [("Voltage × current", power, GREEN)]),
    ]
    draw(args, "energy", columns, panels, [(ON, "Turn-on"), (OFF, "Turn-off")])
    turn_on, turn_off = integral(ON, ON + EDGE), integral(OFF, OFF + EDGE)
    # The mean power between the two edges
    on = integral(ON + EDGE, OFF) / (OFF - ON - EDGE)
    static = measure(columns)
    show([
        ("Energy of the turn-on", turn_on, "nJ"),
        ("Energy of the turn-off", turn_off, "nJ"),
        ("Energy of both edges", turn_on + turn_off, "nJ"),
    ])  # fmt: skip
    print(f"Mean power at {args.frequency:g} MHz, on for half of the time")
    show([
        ("  Edges", (turn_on + turn_off) * args.frequency, "mW"),
        ("  While it is on", 1e3 * on / 2, "mW"),
        ("  Driver", (static["power_on_mW"] + static["power_off_mW"]) / 2, "mW"),
    ])  # fmt: skip


def hold(args):
    columns = simulate(args, "hold", hold_test(args.case, driver(args), args.supply))
    time, _, _, out, drain, vss, *_ = columns
    panels = [
        ("Drain voltage (V)", [("Drain", drain - vss, RED)]),
        ("Gate voltage (V)", [("Gate", out - vss, BLUE)]),
    ]
    args.span = 10
    draw(args, "hold", columns, panels, [(OFF_EDGE, "The input of the driver stays low")])
    show([("Highest gate voltage", (out - vss)[time > OFF_EDGE - 1].max(), "V")])


def supply(args):
    lines = hold_test(args.case, driver(args), args.supply)
    lines = [f"Vvdd vdd0 0 {args.logic:g}" if x.startswith("Vvdd") else x for x in lines]
    columns = simulate(args, "supply", lines)
    show([("Gate voltage, input low", float(np.interp(300, columns[0], columns[3])), "V")])


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("analysis", choices=("edges", "energy", "hold", "supply"))
    parser.add_argument("--switch", type=float, default=288, help="switch of stage 2, in µm")
    parser.add_argument("--load", type=float, default=36, help="load of stage 2, in µm")
    parser.add_argument("--supply", type=float, default=6.5, help="supply of stage 2, in V")
    parser.add_argument("--logic", type=float, default=5, help="for supply: the 5 V supply, in V")
    parser.add_argument("--frequency", type=float, default=1, help="for energy, in MHz")
    parser.add_argument("--span", type=float, default=15, help="length of the plot, in ns")
    parser.add_argument("--slowest", action="store_true", help="the slowest chip, at 150 °C")
    parser.add_argument("--model", type=Path, default=REPO / "build" / "mvsg" / "mvsg.osdi")
    parser.add_argument("--out", type=Path, default=Path("build/lab_d"))
    args = parser.parse_args()
    if not args.model.exists():
        parser.error(f"{args.model} does not exist. First run models/mvsg/build.sh build/mvsg")
    os.environ["OMP_NUM_THREADS"] = "1"
    args.case = SLOWEST if args.slowest else Case()
    args.out.mkdir(parents=True, exist_ok=True)
    {"edges": edges, "energy": energy, "hold": hold, "supply": supply}[args.analysis](args)


if __name__ == "__main__":
    main()
