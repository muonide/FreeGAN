#!/usr/bin/env python3
"""Draw switching.png: how the driver turns the power transistor on and off, in the typical case.

Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
from pathlib import Path

import matplotlib
from simulate import HERE, WIRES, Case, pulse_test, run

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, AQUA, INK, GRID = "#257de0", "#1baf7a", "#52514e", "#e1e0d9"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    args = parser.parse_args()
    time, inside, _, out, drain, ground, *_ = run(
        "ngspice", args.build, pulse_test(Case(), f".include {WIRES}"), Case()
    )
    # The inductance of the ground line moves the source, so measure from there.
    out, drain = out - ground, drain - ground
    plt.rcParams.update({"text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": GRID})
    plt.rcParams.update({"xtick.color": INK, "ytick.color": INK, "axes.titlelocation": "left"})
    figure, axes = plt.subplots(2, 2, figsize=(8, 5), sharex="col", sharey="row")
    for (gate_ax, drain_ax), start, title in zip(
        axes.T, (400, 500), ("Turn-on", "Turn-off"), strict=True
    ):
        gate_ax.plot(time - start, inside, color=AQUA, linewidth=2, label="Input of the driver")
        gate_ax.plot(time - start, out, color=BLUE, linewidth=2, label="Gate of hemt_p")
        drain_ax.plot(time - start, drain, color=BLUE, linewidth=2)
        gate_ax.set_title(title)
        gate_ax.set_xlim(-2, 15)
        drain_ax.set_xlabel("Time after the input starts to change (ns)")
        for ax in (gate_ax, drain_ax):
            ax.grid(color=GRID, linewidth=0.8)
            ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].set_ylabel("Voltage (V)")
    axes[1, 0].set_ylabel("Drain voltage (V)")
    axes[0, 0].legend(frameon=False, loc="lower right")
    figure.tight_layout()
    figure.savefig(HERE / "switching.png", dpi=150)


if __name__ == "__main__":
    main()
