#!/usr/bin/env python3
"""Test A: predict the published inverters of jia2021inverter.

The script simulates each case of published_inverters.csv in ngspice, with the typical cards and
with the two extreme corners of each device. It writes results_inverters.csv, and prints which
values are inside the limits of validation/README.md. Run it in the tool container, after
models/mvsg/build.sh.
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = HERE.parent / "models"
sys.path.insert(0, str(MODELS / "corners"))
from make_corners import change  # noqa: E402

LOAD_WIDTH, LOAD_LENGTH = 14.0, 1.5  # um, from the paper
SWITCH_LENGTH = 1.8  # um, from the paper
CORNERS = ("tt", "ff", "ss", "fs", "sf")
# (absolute limit in volts, relative limit). README.md gives the reasons.
LIMITS = {
    "voh_V": (0.05, None), "vol_V": (0.05, None), "vm_V": (0.19, None),
    "gain": (None, 0.30), "nml_V": (0.19, None), "nmh_V": (0.19, None),
}  # fmt: skip


def crossing(x, y, level):
    """Return all x where y crosses the level, by linear interpolation."""
    i = np.nonzero(np.diff(np.sign(y - level)))[0]
    return x[i] + (level - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i])


def measure(vin, vout):
    """Return the quantities of one transfer curve."""
    slope = np.gradient(vout, vin)
    ends = crossing(vin, slope, -1.0)
    if len(ends) < 2:
        raise ValueError("the slope does not cross -1 twice")
    high, low = float(vout[0]), float(vout[-1])
    return {
        "voh_V": high,
        "vol_V": low,
        "vm_V": float(crossing(vin, vout - vin, 0.0)[0]),
        "gain": float(-slope.min()),
        "nml_V": float(ends[0] - low),
        "nmh_V": float(high - ends[-1]),
    }


def simulate(osdi, cards, ratio, vdd, temp):
    """Return (input, output) of one inverter."""
    width = ratio * LOAD_WIDTH / LOAD_LENGTH * SWITCH_LENGTH
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        lines = ["* inverter", *cards, f"Vdd vdd 0 {vdd}", "Vin in 0 0"]
        lines += [
            f"Xe out in 0 0 jia2021_e w={width}u",
            f"Xd vdd out out 0 jia2021_d w={LOAD_WIDTH}u",
        ]
        lines += [f".options temp={temp} reltol=1e-5", ".control", f"pre_osdi {osdi}"]
        lines += ["set wr_singlescale", "set numdgt=10", f"dc Vin 0 {vdd} 0.01"]
        lines += ["wrdata out.txt v(out)", ".endc", ".end", ""]
        (folder / "deck.cir").write_text("\n".join(lines))
        subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, timeout=60)
        rows = np.loadtxt(folder / "out.txt")
    if len(rows) < vdd / 0.01:
        raise ValueError("the sweep did not finish")
    return rows[:, 0], rows[:, 1]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--out", type=Path, default=HERE / "results_inverters.csv")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    texts = [(MODELS / "cards/ngspice" / f"jia2021_{x}.lib").read_text("utf-8") for x in "ed"]
    strengths = json.loads((MODELS / "corners/summary.json").read_text("utf-8"))
    decks = {
        corner: [
            change(text, strengths[c]["threshold_shift_V"], strengths[c]["scale"])
            for text, c in zip(texts, corner, strict=True)
        ]
        for corner in CORNERS
    }
    with open(HERE / "published_inverters.csv", encoding="utf-8", newline="") as file:
        cases = list(csv.DictReader(file))

    def run(job):
        case, corner = job
        size = (float(case[k]) for k in ("beta_ratio", "vdd_V", "temp_C"))
        try:
            return measure(*simulate(osdi, decks[corner], *size))
        except ValueError:  # The strong switch of a corner can leak too much to make a logic level.
            if corner == "tt":
                raise
            return dict.fromkeys(LIMITS, float("nan"))

    jobs = [(case, corner) for case in cases for corner in CORNERS]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        found = dict(zip([(c["case"], k) for c, k in jobs], pool.map(run, jobs), strict=True))

    rows = []
    for case in cases:
        for quantity, (absolute, relative) in LIMITS.items():
            published = float(case[quantity])
            value = found[case["case"], "tt"][quantity]
            spread = [found[case["case"], corner][quantity] for corner in CORNERS]
            low, high = np.nanmin(spread), np.nanmax(spread)
            limit = absolute if absolute else relative * published
            rows.append({
                "case": case["case"], "quantity": quantity, "published": published,
                "predicted": round(value, 3), "error": round(value - published, 3),
                "limit": round(limit, 3), "inside_limit": abs(value - published) <= limit,
                "corner_min": round(low, 3), "corner_max": round(high, 3),
                "inside_corners": bool(low <= published <= high),
            })  # fmt: skip
    with open(args.out, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for quantity in LIMITS:
        part = [r for r in rows if r["quantity"] == quantity]
        inside = sum(r["inside_limit"] for r in part)
        corners = sum(r["inside_corners"] for r in part)
        rms = float(np.sqrt(np.mean([r["error"] ** 2 for r in part])))
        print(f"{quantity}: {inside} of {len(part)} inside the limit, {corners} inside the corners,"
              f" RMS error {rms:.3f}")  # fmt: skip
    print(f"All: {sum(r['inside_limit'] for r in rows)} of {len(rows)} inside the limit")


if __name__ == "__main__":
    main()
