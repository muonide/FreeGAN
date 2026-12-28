#!/usr/bin/env python3
"""Compare the predictions of test F with the measured values, by the rules in gate_driver.md.

It reads the predictions and gate_driver/measured.csv, and writes the result of every value.
"""

import argparse
import csv
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent / "gate_driver"
LIMITS = {"VGS_peak_V": 10, "tr_GS_ns": 30, "tf_GS_ns": 30, "ton_ns": 30, "toff_ns": 30}  # %
HEADER = ["circuit", "note", "threshold_shift_V", "quantity", "measured", "predicted"]
HEADER += ["error_percent", "limit_percent", "inside"]
NEEDED = 0.8  # of all counted values
CARD = "card of the tested transistor"
PRINTED = "package 0.9 nF"


def read(name):
    with open(HERE / name, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def at_supply(rows, high, name):
    """Return the predicted value at the supply that gives the measured steady gate voltage."""
    rows = sorted(rows, key=lambda row: float(row["supply_V"]))
    steady = [float(row["VGS_high_V"]) for row in rows]
    if not steady[0] <= high <= steady[-1] or np.any(np.diff(steady) <= 0):
        raise ValueError(f"no single supply gives {high} V")
    return float(np.interp(high, steady, [float(row[name]) for row in rows]))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--out", type=Path, default=HERE / "results.csv")
    args = parser.parse_args()
    predicted, results = read("predicted.csv") + read("predicted_at_supply.csv"), []
    for row in read("measured.csv"):
        circuit, high = row["circuit"], float(row["VGS_high_V"])
        for note in ("", PRINTED, CARD, f"{CARD} {PRINTED}"):
            chosen = [r for r in predicted if (r["circuit"], r["note"]) == (circuit, note)]
            shifts = sorted({float(r["threshold_shift_V"]) for r in chosen})
            for shift in shifts:
                case = [r for r in chosen if float(r["threshold_shift_V"]) == shift]
                for name, limit in LIMITS.items():
                    if not row[name]:
                        continue  # The figure is too coarse
                    measured = float(row[name])
                    value = at_supply(case, high, name)
                    error = 100 * (value / measured - 1)
                    results.append(
                        [circuit, note, f"{shift:g}", name, f"{measured:g}", f"{value:.2f}"]
                        + [f"{error:.0f}", limit, "yes" if abs(error) <= limit else "no"]
                    )
    with open(args.out, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(results)

    for note, shift in dict.fromkeys((row[1], row[2]) for row in results):
        rows = [row for row in results if (row[1], row[2]) == (note, shift)]
        inside = sum(row[-1] == "yes" for row in rows)
        average = np.nanmean([abs(float(row[6])) for row in rows])
        verdict = ""
        if (note, shift) == ("", "0"):
            verdict = "  PASS" if inside >= NEEDED * len(rows) else "  FAIL"
        name = f"{note or 'main prediction'}, threshold {float(shift):+.2f} V"
        print(f"{name}: {inside} of {len(rows)} inside, average {average:.0f} %{verdict}")


if __name__ == "__main__":
    main()
