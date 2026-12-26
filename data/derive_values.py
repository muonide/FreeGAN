#!/usr/bin/env python3
"""Print the values that provenance entries derive from the curves in data/curves/."""

import argparse
import csv
from pathlib import Path

import numpy as np

CURVES = Path(__file__).resolve().parent / "curves"


def load(name, x, y):
    """Return the curves of one file as {curve_id: array of (x, y)}, sorted by x."""
    curves = {}
    with open(CURVES / name, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            curves.setdefault(row["curve_id"], []).append((float(row[x]), float(row[y])))
    return {key: np.array(sorted(points)) for key, points in curves.items()}


def threshold(curve, window):
    """Return the VGS where the steepest line through the linear ID-VGS curve meets ID = 0.

    The line is a fit to the points in a window of this width, in volts.
    """
    best_slope, best_vth = 0, None
    for start in curve[:, 0]:
        part = curve[(curve[:, 0] >= start) & (curve[:, 0] <= start + window)]
        if len(part) < 4 or np.ptp(part[:, 0]) < 0.75 * window:
            continue
        slope, offset = np.polyfit(part[:, 0], part[:, 1], 1)
        if slope > best_slope:
            best_slope, best_vth = slope, -offset / slope
    return best_vth


def at(curve, x):
    return float(np.interp(x, curve[:, 0], curve[:, 1]))


def show(name, value, unit):
    print(f"{name:52s} {value:10.4g} {unit}")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    transfer = load("dc_transfer.csv", "vgs_V", "id_A_per_m")
    output = load("dc_output.csv", "vds_V", "id_A_per_m")

    print("Threshold voltage, linear extrapolation")
    dc = []
    swing = []
    for device in range(1, 5):
        low = transfer[f"zhai2025_e_tr_vd1_dev{device}_log"]
        high = transfer[f"zhai2025_e_tr_vd1_dev{device}_lin"]
        dc.append(threshold(np.vstack([low[low[:, 1] > 1], high]), 0.5))
        decades = np.log10(low[:, 1])
        part = (decades > -3) & (decades < -0.5)
        swing.append(1000 / np.polyfit(low[part, 0], decades[part], 1)[0])
    show("zhai2025_e, DC, VDS = 1 V, mean of 4", np.mean(dc), "V")
    show("zhai2025_e, pulsed, VDS = 1 V", threshold(transfer["zhai2025_e_tr_pulsed_vd1"], 0.6), "V")
    for temp in (25, 200):
        show(f"jia2021_e, {temp} C", threshold(transfer[f"jia2021_e_tr_{temp}C_vd10"], 0.6), "V")
    for temp in (25, 50, 75, 100, 125, 150):
        curve = transfer[f"huang2018_d_tr_{temp}C_vd1"]
        show(f"huang2018_d, {temp} C", threshold(curve, 0.45), "V")

    print("Subthreshold swing, 1 uA/mm to 0.3 mA/mm")
    show("zhai2025_e, VDS = 1 V, mean of 4", np.mean(swing), "mV/dec")

    print("Largest drain current")
    for name, curve in output.items():
        show(name, curve[:, 1].max(), "mA/mm")

    print("On-resistance at VDS = 1 V")
    for temp in (25, 50, 75, 100, 125, 150):
        show(f"huang2018_d, {temp} C", 1000 / at(output[f"huang2018_d_out_{temp}C"], 1), "ohm*mm")

    print("Sheet resistance of the access region, slope of RON against LGD")
    ron = load("ron_vs_lgd.csv", "lgd_um", "ron_ohm_mm")["zhai2025_e_ron_lgd"]
    slope, cov = np.polyfit(np.round(ron[:, 0] * 2) / 2, ron[:, 1], 1, cov=True)
    show("zhai2025_e", slope[0] * 1000, f"ohm/sq (standard error {cov[0, 0] ** 0.5 * 1000:.0f})")

    print("Gate capacitance at VGS = 5 V")
    for name, curve in load("gate_cv.csv", "vgs_V", "c_F_per_m2").items():
        show(name, at(curve, 5) * 1e-4, "F/cm2")

    print("Gate current at VGS = 5 V")
    for name, curve in load("gate_current.csv", "vgs_V", "ig_abs_A_per_m").items():
        if curve[-1, 0] >= 5:
            show(name, at(curve, 5), "mA/mm")

    print("Drain leakage at VDS = 15 V, VGS = -1 V")
    leakage = load("off_state.csv", "vds_V", "id_A_per_m")
    for name, curve in leakage.items():
        show(name, at(curve, 15), "mA/mm")

    print("Thermal resistance, line through the origin, below 3.3 W/mm")
    for name, curve in load("self_heating.csv", "power_W_per_mm", "temp_rise_K").items():
        power, rise = curve[curve[:, 0] < 3.3].T
        show(name, (power * rise).sum() / (power**2).sum(), "K*mm/W")


if __name__ == "__main__":
    main()
