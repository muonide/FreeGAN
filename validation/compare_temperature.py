#!/usr/bin/env python3
"""Test D: compare the saved predictions with the inverters of yuan2022thesis, Fig. 4-2.

The script reads the predictions and two circuit files in data/curves/. It simulates
nothing. It writes results_temperature.csv, and prints which values are inside the limits of
temperature.md.
"""

import argparse
import csv
from pathlib import Path

import numpy as np
from run_inverters import measure

HERE = Path(__file__).resolve().parent
CURVES = HERE.parent / "data" / "curves"
LIMITS = {  # (limit in volts, relative limit)
    "vol_V": (0.05, None), "swing_V": (0.1, None), "vm_V": (0.19, None),
    "nml_V": (0.19, None), "nmh_V": (0.19, None), "gain": (None, 0.30),
}  # fmt: skip
# We knew these values before the prediction, so they do not count: (load, quantity, supply)
KNOWN = {
    ("ED", "vol_V", 5), ("ED", "swing_V", 5),
    ("ED", "vm_V", 5), ("EE", "vm_V", 5), ("EE", "gain", 5),
}  # fmt: skip


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def published():
    """Return {(load, quantity, supply, temperature): (figure, value)}."""
    found = {}
    for r in read(CURVES / "circuit_levels.csv"):
        if not r["curve_id"].startswith("yuan2022"):
            continue
        figure = "4-2(b)" if r["quantity"].startswith("vo") else "4-2(c)"
        key = r["load"], r["quantity"], round(float(r["vdd_V"])), int(r["temp_C"])
        found[key] = figure, float(r["value_V"])
    for load, _, vdd, temp in [k for k in found if k[1] == "voh_V"]:
        high, low = (found[load, q, vdd, temp][1] for q in ("voh_V", "vol_V"))
        found[load, "swing_V", vdd, temp] = "4-2(b)", high - low
    curves = {}
    for r in read(CURVES / "circuit_transfer.csv"):
        curves.setdefault(r["curve_id"], []).append(r)
    for name, figure in (
        ("yuan2022_inverter_ED_300C", "4-2(a)"), ("yuan2022_inverter_EE_300C", "4-2(a)"),
        ("yuan2022_inverter2_ED_400C", "4-2(d)"), ("yuan2022_inverter2_ED_500C", "4-2(d)"),
    ):  # fmt: skip
        rows = curves[name]
        points = np.array([(float(r["vin_V"]), float(r["vout_V"])) for r in rows])
        points = points[np.r_[True, np.diff(points[:, 0]) > 1e-4]]
        for quantity, value in measure(*points.T).items():
            key = name.split("_")[2], quantity, 5, int(rows[0]["temp_C"])
            found.setdefault(key, (figure, value))  # The levels of (b) and (c) come first.
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=HERE / "predicted_temperature.csv")
    parser.add_argument("--out", type=Path, default=HERE / "results_temperature.csv")
    args = parser.parse_args()
    predicted = {}
    for r in read(args.predictions):
        r["swing_V"] = float(r["voh_V"]) - float(r["vol_V"])
        for quantity in LIMITS:
            key = r["load"], quantity, float(r["vdd_V"]), int(r["temp_C"])
            value = float(r[quantity]) if r[quantity] != "" else float("nan")
            predicted[r["cards"], *key] = value
    names = sorted({key[0] for key in predicted})
    rows = []
    for key, (figure, value) in sorted(published().items(), key=lambda x: (x[0][3], x[0])):
        load, quantity, vdd, temp = key
        if quantity not in LIMITS:
            continue
        absolute, relative = LIMITS[quantity]
        limit = absolute if absolute else relative * value
        row = {
            "figure": figure, "load": load, "quantity": quantity, "vdd_V": vdd, "temp_C": temp,
            "counts": temp <= 300 and key[:3] not in KNOWN,
            "published": round(value, 3), "limit": round(limit, 3),
        }  # fmt: skip
        for cards in names:
            got = predicted[cards, *key]
            row[cards] = round(got, 3)
            row[f"{cards}_inside"] = bool(abs(got - value) <= limit)
        rows.append(row)
    with open(args.out, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(*r.values())
    part = [r for r in rows if r["counts"]]
    for cards in names:
        print(f"{cards}: {sum(r[f'{cards}_inside'] for r in part)} of {len(part)} inside")


if __name__ == "__main__":
    main()
