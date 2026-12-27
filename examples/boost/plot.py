#!/usr/bin/env python3
"""Draw the pictures of the boost converter: waves.png, losses.png, and startup.png.

waves.png and losses.png come from a new simulation of the typical case. startup.png needs the
waves that "startup.py build/mvsg --waves build/boost" stores. Run it in the tool container.
"""

import argparse
from pathlib import Path

import matplotlib
import numpy as np
from simulate import HERE, PERIOD, START, Case, measure, steady_state

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, AQUA, RED, INK, GRID = "#257de0", "#1baf7a", "#d8433b", "#52514e", "#e1e0d9"


def style(axes):
    for ax in axes:
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)


def draw_waves(waves):
    """Draw two equal periods. The simulation has one period in the steady state."""
    inside = (waves["time"] >= START) & (waves["time"] <= START + PERIOD)
    time = waves["time"][inside] - START - 10
    time = np.concatenate([time, time + PERIOD]) / 1000
    w = {name: np.tile(values[inside], 2) for name, values in waves.items()}
    figure, axes = plt.subplots(4, 1, figsize=(8, 8), sharex=True)
    axes[0].plot(time, w["gate"] - w["vss"], color=BLUE, linewidth=2)
    axes[0].set_title("Gate of the switch: on, then off")
    axes[0].set_ylabel("V")
    axes[1].plot(time, w["switch"], color=BLUE, linewidth=2)
    axes[1].set_title("Switch node: near 0 V, then just above the output voltage")
    axes[1].set_ylabel("V")
    # Leave out 25 ns after each edge, where short spikes charge the capacitances.
    calm = (1000 * time % (PERIOD / 2) > 25) & (1000 * time % (PERIOD / 2) < PERIOD / 2 - 2)
    for name in ("i_coil", "i_drain", "i_rect"):
        w[name] = np.where(calm, w[name], np.nan)
    axes[2].plot(time, 1e3 * w["i_coil"], color=INK, linewidth=5, alpha=0.25, label="Inductor")
    axes[2].plot(time, 1e3 * w["i_drain"], color=BLUE, linewidth=2, label="Switch")
    axes[2].plot(time, 1e3 * w["i_rect"], color=AQUA, linewidth=2, label="Rectifier")
    axes[2].set_title("The inductor current goes through the switch, then through the rectifier")
    axes[2].set_ylabel("mA")
    axes[2].set_ylim(-5, 70)
    axes[2].legend(frameon=False, ncols=3, loc="upper right")
    axes[3].plot(time, w["vout"], color=BLUE, linewidth=2)
    axes[3].set_title("Output: the capacitor feeds the load while the switch is on")
    axes[3].set_ylabel("V")
    axes[3].ticklabel_format(useOffset=False)
    axes[3].set_xlabel("Time (µs)")
    axes[3].set_xlim(0, 2)
    style(axes)
    figure.tight_layout()
    figure.savefig(HERE / "waves.png", dpi=150)


def draw_losses(found):
    """Draw where the lost power goes."""
    parts = {
        "Logic, 5 V supply": found["logic_5V_mW"],
        "Gate driver, 6.5 V supply": found["driver_6V5_mW"],
        "Switch, at the edges": found["switching_mW"],
        "Rectifier": found["rectifier_mW"],
        "Switch, while on": found["conduction_mW"],
        "Winding of the inductor": found["winding_mW"],
    }
    parts = dict(sorted(parts.items(), key=lambda part: part[1]))
    figure, ax = plt.subplots(figsize=(8, 3))
    bars = ax.barh(list(parts), list(parts.values()), color=BLUE, height=0.6)
    ax.bar_label(bars, fmt="%.0f mW", padding=4, color=INK)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xticks([])
    ax.tick_params(length=0)
    figure.tight_layout()
    figure.savefig(HERE / "losses.png", dpi=150)


def draw_startup(folder):
    """Compare a slow input ramp with a fast one."""
    figure, axes = plt.subplots(2, 2, figsize=(8, 5), sharey="row")
    for (top, bottom), name, title in zip(
        axes.T, ("ramp", "step"), ("Input rises in 2 ms", "Input rises in 1 µs"), strict=True
    ):
        waves = np.load(folder / f"{name}.npz")
        time, coil = waves["time"] / 1e6, 1e3 * waves["i_coil"]
        top.plot(time, waves["vout"], color=BLUE, linewidth=2)
        # The ripple is too fast for this scale, so show the current at each turn-off.
        ends = np.arange(100 + PERIOD / 2, waves["time"][-1], PERIOD)
        bottom.plot(ends / 1e6, np.interp(ends / 1e6, time, coil), color=BLUE, linewidth=2)
        bottom.axhline(50, color=RED, linewidth=1.5, linestyle="--")
        top.set_title(title)
        bottom.set_xlabel("Time (ms)")
        style((top, bottom))
    axes[0, 0].set_ylabel("Output voltage (V)")
    axes[1, 0].set_ylabel("Peak inductor current (mA)")
    axes[1, 0].text(0, 60, "Limit of the switch, 50 mA", color=RED)
    figure.tight_layout()
    figure.savefig(HERE / "startup.png", dpi=150)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--startup", type=Path, help="directory with the waves of startup.py")
    args = parser.parse_args()
    plt.rcParams.update({"text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": GRID})
    plt.rcParams.update({"xtick.color": INK, "ytick.color": INK, "axes.titlelocation": "left"})
    waves, distance = steady_state("ngspice", args.build, Case())
    draw_waves(waves)
    draw_losses(measure(waves, distance, Case()))
    if args.startup:
        draw_startup(args.startup)


if __name__ == "__main__":
    main()
