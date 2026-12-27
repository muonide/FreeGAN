#!/usr/bin/env python3
"""Test B: compare the saved predictions with the measured circuits of yuan2022thesis.

The script reads predicted_rings.csv, predicted_inverter.csv, and the two circuit files in
data/curves/. It simulates nothing. It writes results_circuits.csv, and prints which values are
inside the limits of README.md.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

import numpy as np
from run_inverters import CORNERS, LIMITS, measure

HERE = Path(__file__).resolve().parent
CURVES = HERE.parent / "data" / "curves"
STAGES = "7"  # the predicted ring oscillator
DELAY_LIMIT, RATIO_LIMIT = 0.30, 0.15  # README.md gives the reasons
# figure: (curve of the measured delays, reference condition of the ratios, compared conditions)
FIGURES = {
    "4-3(b)": ("yuan2022_ring7_vdd", (5, 25), [(4, 25), (5, 25), (6, 25)]),
    "4-3(e)": ("yuan2022_ring7_temp", (5, 25), [(5, 25), (5, 150)]),
}


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def row(figure, quantity, condition, published, predicted, limit):
    """Return one line of the result. predicted holds one value for each corner."""
    value = predicted["tt"]
    low, high = min(predicted.values()), max(predicted.values())
    return {
        "figure": figure, "quantity": quantity, "condition": condition,
        "published": round(published, 3), "predicted": round(value, 3),
        "error": round(value - published, 3),
        "error_percent": round(100 * (value / published - 1), 1),
        "limit": round(limit, 3), "inside_limit": abs(value - published) <= limit,
        "corner_min": round(low, 3), "corner_max": round(high, 3),
        "inside_corners": low <= published <= high,
    }  # fmt: skip


def rings(folder):
    """Compare the delays, and the ratios of two delays of one figure."""
    predicted = {
        (r["corner"], float(r["vdd_V"]), float(r["temp_C"])): float(r["delay_ns"])
        for r in read(folder / "predicted_rings.csv")
        if r["wires"] == "typical" and float(r["fringe_F_per_m"]) == 1e-10
    }
    rows = []
    for figure, (curve, reference, conditions) in FIGURES.items():
        published = {
            (round(float(r["vdd_V"]), 1), round(float(r["temp_C"]))): float(r["delay_ns"])
            for r in read(CURVES / "circuit_delay.csv")
            if r["curve_id"] == curve and r["stages"] == STAGES
        }
        for condition in conditions:
            text = "{} V, {} C".format(*condition)
            values = {corner: predicted[corner, *condition] for corner in CORNERS}
            limit = DELAY_LIMIT * published[condition]
            rows.append(row(figure, "delay_ns", text, published[condition], values, limit))
        for condition in conditions:
            if condition == reference:
                continue
            text = "{} V, {} C to {} V, {} C".format(*condition, *reference)
            ratio = published[condition] / published[reference]
            values = {c: predicted[c, *condition] / predicted[c, *reference] for c in CORNERS}
            rows.append(row(figure, "delay_ratio", text, ratio, values, RATIO_LIMIT * ratio))
    return rows


def inverter(folder):
    """Compare the transfer curve. Both curves use the input steps of the prediction, 0.05 V."""
    table = read(folder / "predicted_inverter.csv")
    vin = np.array([float(r["vin_V"]) for r in table])
    points = read(CURVES / "circuit_transfer.csv")
    points = [r for r in points if r["curve_id"] == "yuan2022_inverter_25C"]
    x, y = (np.array([float(r[name]) for r in points]) for name in ("vin_V", "vout_V"))
    published = measure(vin, np.interp(vin, x, y))
    found = {c: measure(vin, np.array([float(r[f"vout_{c}_V"]) for r in table])) for c in CORNERS}
    rows = []
    for quantity, (absolute, relative) in LIMITS.items():
        value = published[quantity]
        values = {corner: found[corner][quantity] for corner in CORNERS}
        limit = absolute if absolute else relative * value
        rows.append(row("3-7", quantity, "5 V, 25 C", value, values, limit))
    return rows


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--predictions", type=Path, default=HERE, help="round2 for the new cards")
    parser.add_argument("--out", type=Path, default=HERE / "results_circuits.csv")
    args = parser.parse_args()
    rows = rings(args.predictions) + inverter(args.predictions)
    with open(args.out, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(
            f"Fig. {r['figure']}, {r['quantity']}, {r['condition']}: published {r['published']},"
            f" predicted {r['predicted']} ({r['error_percent']:+} %),"
            f" {'inside' if r['inside_limit'] else 'OUTSIDE'} the limit"
        )
    count = Counter(r["inside_limit"] for r in rows)
    print(f"All: {count[True]} of {len(rows)} inside the limit")


if __name__ == "__main__":
    main()
