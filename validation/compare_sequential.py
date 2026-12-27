#!/usr/bin/env python3
"""Test C: compare the saved predictions with the flip-flop, the latch, and the gates of MIT.

The script reads predicted_setup.csv, predicted_levels.csv, and two files in data/curves/. It
simulates nothing. It writes results_sequential.csv, and prints which values are inside the limits
of sequential.md.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

from compare_circuits import CURVES, read, row

HERE = Path(__file__).resolve().parent
SETUP_LIMIT, RATIO_LIMIT = 0.30, 0.15
LOW_LIMIT, HIGH_LIMIT = 0.1, 0.25  # V
HOT = 300
SETUPS = {"4-6(e)": "yuan2022_dff_setup", "xie 5(d)": "xie2023_dff_setup"}
# (figure, curve, circuit, output): the state in each part of the waveform, with its times in ms
GATES = {
    ("xie 3(b)", "xie2023_nand", "nand", "y"): ("00", "10", "11", "01"),
    ("xie 3(b)", "xie2023_nor", "nor", "y"): ("00", "10", "11", "01"),
    ("xie 3(d)", "xie2023_xor", "alu", "y_xor"): ("00", "01", "11", "10"),
    ("xie 3(d)", "xie2023_greater", "alu", "y_gt"): ("00", "01", "11", "10"),
}
# The clock is high in both states, as in the prediction.
STORED = {"stored 1": (0.72, 1.15), "stored 0": (1.72, 2.13)}


def setup_rows(folder):
    predicted = {
        (r["corner"], int(r["temp_C"])): float(r["setup_ns"])
        for r in read(folder / "predicted_setup.csv")
        if r["wires"] == "yes" and r["setup_ns"] != "fails"
    }
    corners = sorted({corner for corner, _ in predicted})

    def values(temp, reference=None):
        """Return the prediction of each corner, or its ratio to the reference temperature."""
        found = {}
        for corner in corners:
            if (corner, temp) in predicted:
                below = predicted[corner, reference] if reference else 1
                found[corner] = predicted[corner, temp] / below
        return found

    rows = []
    for figure, curve in SETUPS.items():
        published = {
            round(float(r["temp_C"])): float(r["setup_ns"])
            for r in read(CURVES / "circuit_setup.csv")
            if r["curve_id"] == curve and float(r["temp_C"]) < HOT + 5
        }
        first = published[25]
        rows.append(row(figure, "setup_ns", "25 C", first, values(25), SETUP_LIMIT * first))
        for temp, value in published.items():
            if temp != 25:
                ratio = value / first
                text = f"{temp} C to 25 C"
                limit = RATIO_LIMIT * ratio
                rows.append(row(figure, "setup_ratio", text, ratio, values(temp, 25), limit))
    return rows


def level_rows(folder):
    predicted = {}
    for r in read(folder / "predicted_levels.csv"):
        if int(r["temp_C"]) == HOT:
            key = r["circuit"], r["output"], r["state"]
            predicted.setdefault(key, {})[r["corner"]] = float(r["volts"])
    waves = {}
    for r in read(CURVES / "circuit_waveform.csv"):
        waves.setdefault(r["curve_id"], []).append((float(r["time_ms"]), float(r["vout_V"])))

    published = []
    for (figure, curve, circuit, output), states in GATES.items():
        for state, (_, level) in zip(states, waves[curve], strict=True):
            published.append((figure, circuit, output, f"A={state[0]} B={state[1]}", level))
    for circuit in ("latch", "dff"):
        for state, (start, stop) in STORED.items():
            part = [v for t, v in waves[f"yuan2022_{circuit}_q"] if start < t < stop]
            published.append(("4-6(c)", f"mit_{circuit}", "q", state, sum(part) / len(part)))

    rows = []
    for figure, circuit, output, state, level in published:
        name, limit = ("low_V", LOW_LIMIT) if level < 2.5 else ("high_V", HIGH_LIMIT)
        values = predicted[circuit, output, state]
        rows.append(row(figure, name, f"{circuit} {output}, {state}", level, values, limit))
    return rows


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--predictions", type=Path, default=HERE, help="round2 for the new cards")
    parser.add_argument("--out", type=Path, default=HERE / "results_sequential.csv")
    args = parser.parse_args()
    rows = setup_rows(args.predictions) + level_rows(args.predictions)
    with open(args.out, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    count, total = Counter(), Counter()
    for r in rows:
        total[r["quantity"]] += 1
        count[r["quantity"]] += r["inside_limit"]
        print(
            f"Fig. {r['figure']}, {r['quantity']}, {r['condition']}: published {r['published']},"
            f" predicted {r['predicted']}, {'inside' if r['inside_limit'] else 'OUTSIDE'} the limit"
        )
    for quantity, number in total.items():
        print(f"{quantity}: {count[quantity]} of {number} inside the limit")


if __name__ == "__main__":
    main()
