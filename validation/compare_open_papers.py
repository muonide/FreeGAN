#!/usr/bin/env python3
"""Test E: compare the saved predictions with the inverters of lee2023mishemt and wang2025trigate.

The script reads the files in open_papers/ and the circuit files in data/curves/. It simulates
nothing. It writes open_papers/results.csv, and prints the summary for open_papers.md.
"""

import argparse
import csv
from pathlib import Path

import numpy as np
from run_inverters import measure

HERE = Path(__file__).resolve().parent
FOLDER = HERE / "open_papers"
CURVES = HERE.parent / "data" / "curves"
LIMITS = {  # (limit in volts, relative limit)
    "vol_V": (0.05, None), "vm_V": (0.19, None), "gain": (None, 0.30),
    "nml_V": (0.19, None), "nmh_V": (0.19, None),
}  # fmt: skip


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def published():
    """Return {(case, supply, temperature): {quantity: value}}."""
    curves = {}
    for r in read(CURVES / "circuit_transfer.csv"):
        case, _, _ = r["curve_id"].partition("_inverter")
        if case in ("lee2023", "wang2025"):
            key = case, float(r["vdd_V"]), float(r["temp_C"])
            curves.setdefault(key, []).append((float(r["vin_V"]), float(r["vout_V"])))
    found = {}
    for key, points in curves.items():
        points = np.array(sorted(points))
        points = points[np.r_[True, np.diff(points[:, 0]) > 1e-3]]
        found[key] = measure(*points.T)
        if key[0] == "wang2025":
            # One pixel is 0.02 V here, so the slope between two points has no meaning. We take
            # the mean slope between outputs of 3 V and 6.5 V.
            high, low = (np.interp(-v, -points[:, 1], points[:, 0]) for v in (6.5, 3.0))
            found[key]["gain"] = 3.5 / (low - high)
    for r in read(CURVES / "circuit_levels.csv"):
        if r["curve_id"] == "wang2025_vm":
            key = "wang2025", float(r["vdd_V"]), float(r["temp_C"])
            found.setdefault(key, {"vm_V": float(r["value_V"])})
    return found


def table(name):
    rows = read(FOLDER / name)
    return {(r["case"], float(r["vdd_V"]), float(r["temp_C"])): r for r in rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=FOLDER / "results.csv")
    args = parser.parse_args()
    predicted, direct = table("predicted.csv"), table("from_curves.csv")
    rows = []
    for key, values in sorted(published().items()):
        for quantity, (absolute, relative) in LIMITS.items():
            if quantity not in values:
                continue
            value, guess = values[quantity], predicted[key]
            limit = absolute if absolute else relative * value
            got, low, high = (float(guess[quantity + end]) for end in ("", "_p5", "_p95"))
            without = direct.get(key, {}).get(quantity, "")
            moved = direct.get(key, {}).get(quantity.replace("_V", "_transfer_V"), "")
            rows.append({
                "case": key[0], "vdd_V": key[1], "temp_C": key[2], "quantity": quantity,
                "counts": key[0] == "lee2023" or key[2] == 25,
                "published": round(value, 3), "predicted": round(got, 3), "limit": round(limit, 3),
                "inside": bool(abs(got - value) <= limit),
                "range_low": round(low, 3), "range_high": round(high, 3),
                "in_range": bool(low <= value <= high),
                "from_curves": without,
                "from_curves_inside": without and bool(abs(float(without) - value) <= limit),
                "from_moved_curves": moved,
                "from_moved_curves_inside": moved and bool(abs(float(moved) - value) <= limit),
            })  # fmt: skip
    with open(args.out, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(*r.values())
    part = [r for r in rows if r["counts"]]
    for name in ("lee2023", "wang2025", ""):
        chosen = [r for r in part if r["case"].startswith(name)]
        for column in ("inside", "in_range"):
            print(f"{name or 'all'}, {column}: {sum(r[column] for r in chosen)} of {len(chosen)}")
    for quantity in LIMITS:
        chosen = [r for r in part if r["quantity"] == quantity]
        errors = np.array([r["predicted"] - r["published"] for r in chosen])
        rms = np.sqrt((errors**2).mean())
        inside = sum(r["inside"] for r in chosen)
        print(f"{quantity}: {inside} of {len(chosen)} inside, RMS error {rms:.3f}")
    chosen = [r for r in part if r["from_curves"]]
    missed = [r for r in chosen if not r["inside"]]
    own = sum(not r["from_curves_inside"] for r in missed)
    print(f"With a result from the curves: {len(chosen)}, missed by the model: {len(missed)}, "
          f"of these also missed by the curves: {own}")  # fmt: skip
    for column in ("from_curves_inside", "from_moved_curves_inside"):
        print(f"{column}: {sum(bool(r[column]) for r in chosen)} of {len(chosen)}")


if __name__ == "__main__":
    main()
