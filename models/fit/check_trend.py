#!/usr/bin/env python3
"""Compare the temperature trend of hemt_e and hemt_d with measured trends of single transistors.

The fit does not use the curves in data/curves/temperature_trend.csv, or the load line at 500 C.
So this is a check of the temperature behavior, without a circuit. The script writes
trend_check.csv. Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from fit import CURVES, threshold

HERE = Path(__file__).resolve().parent


def sweep(osdi, card, temp, vgs, vds, source):
    """Return (x, drain current in A/m) of a card at one fixed voltage and one sweep."""
    name = card.stem
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        lines = ["* trend", card.read_text(encoding="utf-8"), f"Vg g 0 {vgs}", f"Vd d 0 {vds}"]
        lines += [f"X1 d g 0 0 {name} w=1m", f".options temp={temp} reltol=1e-4", ".control"]
        lines += [f"pre_osdi {osdi}", "set wr_singlescale", f"dc {source} 0 5 0.05"]
        lines += ["wrdata out.txt i(Vd)", ".endc", ".end", ""]
        (folder / "deck.cir").write_text("\n".join(lines))
        subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, timeout=60)
        rows = np.loadtxt(folder / "out.txt")
    return rows[:, 0], -rows[:, 1] / 1e-3


def model_value(osdi, folder, curve, temp):
    """Return the value of the model for one point of temperature_trend.csv, not normalized."""
    card = folder / "hemt_e.lib"
    if curve.endswith("threshold"):
        return threshold(*sweep(osdi, card, temp, 0, 3, "Vg"))
    x, current = sweep(osdi, card, temp, 5, 0, "Vd")
    if curve.endswith("resistance"):
        return 0.1 / np.interp(0.1, x, current) * 1e3
    return float(np.interp(0.5 if curve.endswith("linear") else 5, x, current))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--cards", type=Path, default=HERE.parent / "cards" / "ngspice")
    parser.add_argument("--out", type=Path, default=HERE / "trend_check.csv")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    rows, reference = [], {}
    with open(CURVES / "temperature_trend.csv", encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            curve, temp = r["curve_id"], float(r["temp_C"])
            value = model_value(osdi, args.cards, curve, temp)
            if r["quantity"] == "current_ratio":
                value /= reference.setdefault(curve, value)
            rows.append([curve, round(temp), float(r["value"]), value])
    with open(CURVES / "dc_output.csv", encoding="utf-8", newline="") as file:
        load = [r for r in csv.DictReader(file) if r["curve_id"].startswith("yuan2022_d_load")]
    for temp in ("25", "300", "500"):
        points = [(float(r["vds_V"]), float(r["id_A_per_m"])) for r in load if r["temp_C"] == temp]
        x, current = sweep(osdi, args.cards / "hemt_d.lib", temp, 0, 0, "Vd")
        for vds in (1.05, 3.45):
            measured = float(np.interp(vds, *zip(*sorted(points), strict=True)))
            got = float(np.interp(vds, x, current))
            rows.append([f"yuan2022_d_load_{vds}V_A_per_m", int(temp), measured, got])
    with open(args.out, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["trend", "temp_C", "measured", "model", "error_percent"])
        for name, temp, measured, value in rows:
            error = 100 * (value / measured - 1)
            writer.writerow([name, temp, f"{measured:.4g}", f"{value:.4g}", f"{error:.1f}"])
            print(f"{name:32} {temp:4} C  {measured:8.3f} {value:8.3f} {error:7.1f} %")


if __name__ == "__main__":
    main()
