#!/usr/bin/env python3
"""Test E: predict the inverters of lee2023mishemt and wang2025trigate.

The script writes three files to validation/open_papers/:

- predicted.csv: the levels, the switching point, the gain, and the noise margins, with a range
- predicted_curves.csv: the transfer curves
- from_curves.csv: the switching point and the output low from the published transistor curves,
  without a model

Run it in the tool container, after models/mvsg/build.sh. open_papers.md has the rules.
"""

import argparse
import csv
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from run_inverters import measure

HERE = Path(__file__).resolve().parent
FOLDER = HERE / "open_papers"
CURVES = HERE.parent / "data" / "curves"
sys.path.insert(0, str(HERE.parent / "models" / "corners"))
from make_corners import change  # noqa: E402

# Widths of switch and load in um. The paper of Lee gives only the ratio, 17.6. Its transistors
# are 440 um wide. It does not give the supply voltage in the text, so we predict many.
CASES = {
    "lee2023": {
        "widths": (440.0, 25.0), "supplies": (2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15),
        "temps": (25, 50, 100, 150, 200, 250, 300, 350, 400),
    },
    "wang2025": {
        "widths": (100.0, 10.0), "supplies": (10,), "temps": (25, 50, 100, 150, 200, 250),
    },
}  # fmt: skip
PAIRS = 200
SIGMA_VTH, SIGMA_CURRENT = 0.094, 0.08  # yuan2022thesis, Section 2.4
GROUP = 25  # inverters in one netlist
STEP = 0.02
QUANTITIES = ("voh_V", "vol_V", "vm_V", "gain", "nml_V", "nmh_V")


def card(case, kind, temp):
    """Return the text of a card. Two temperatures of one paper have their own cards."""
    own = FOLDER / "cards/ngspice" / f"{case}_{kind}_{temp}C.lib"
    path = own if own.is_file() else own.with_name(f"{case}_{kind}.lib")
    return path.read_text(encoding="utf-8").replace(path.stem, f"{case}_{kind}")


def simulate(osdi, case, vdd, temp, changes):
    """Return (input, outputs) for one inverter for each pair of changes."""
    switch, load = CASES[case]["widths"]
    lines = ["* inverters", f"Vdd vdd 0 {vdd}", "Vin in 0 0"]
    for i, pair in enumerate(changes):
        for kind, (shift, scale) in zip("ed", pair, strict=True):
            text = change(card(case, kind, temp), shift, scale)
            lines.append(text.replace(f".subckt {case}_{kind}", f".subckt {kind}{i}"))
        lines += [f"Xe{i} out{i} in 0 0 e{i} w={switch}u"]
        lines += [f"Xd{i} vdd out{i} out{i} 0 d{i} w={load}u"]
    lines += [f".options temp={temp} reltol=1e-5", ".control", f"pre_osdi {osdi}"]
    lines += ["set wr_singlescale", "set numdgt=10", f"dc Vin 0 {vdd} {STEP}"]
    lines += ["wrdata out.txt " + " ".join(f"v(out{i})" for i in range(len(changes)))]
    lines += [".endc", ".end", ""]
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "deck.cir").write_text("\n".join(lines))
        subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, timeout=300)
        rows = np.loadtxt(folder / "out.txt", ndmin=2)
    if rows[-1, 0] < vdd - 1.5 * STEP:
        raise ValueError(f"{case}, {vdd} V, {temp} C: the sweep did not finish")
    return rows[:, 0], rows[:, 1:].T


def quantities(vin, vout):
    try:
        return measure(vin, vout)
    except (ValueError, IndexError):  # not a working inverter
        return {"voh_V": vout[0], "vol_V": vout[-1]}


# ---------------------------------------------------------------- without a model


@lru_cache
def published(name, curve):
    """Return the points of one transistor curve."""
    x = "vgs_V" if name == "dc_transfer.csv" else "vds_V"
    with open(CURVES / name, encoding="utf-8", newline="") as file:
        rows = [r for r in csv.DictReader(file) if r["curve_id"] == curve]
    points = np.array(sorted((float(r[x]), float(r["id_A_per_m"])) for r in rows))
    return np.vstack([[0, 0], points]) if x == "vds_V" else points


def at(points, x):
    return np.interp(x, points[:, 0], points[:, 1])


def load_line(switch, load, ratio, vdd):
    """Return (switching point, output low). switch(vgs, vds) and load(vds) give currents."""
    result = []
    for gate in (lambda x: x, lambda x: vdd):
        low, high = 0.0, float(vdd)
        for _ in range(16):  # With more output voltage, the load gets weaker.
            x = (low + high) / 2
            low, high = (low, x) if ratio * switch(gate(x), x) >= load(vdd - x) else (x, high)
        result.append(high)
    return result


def threshold_shift(temp):
    """Return the shift of the e-mode transfer curve of Lee since 25 C, near 5 A/m."""
    points = [published("dc_transfer.csv", f"lee2023_e_tr_{t}C_vd1") for t in (25, temp)]
    cold, hot = (float(np.interp(5, p[:, 1], p[:, 0])) for p in points)
    return hot - cold


def lee_curves(temp, use_transfer):
    """Return the two currents of Lee.

    The output curves at 25 C, with the shift and the scale of the hot curves. The transfer curve
    of the paper gives more current than its output curves at the same bias. With use_transfer,
    the output curves move along the gate voltage until both agree at 5 A/m.
    """
    gates = np.arange(1, 9)
    family = [published("dc_output.csv", f"lee2023_e_out_25C_vg{g}") for g in gates]
    hot = published("dc_output.csv", f"lee2023_e_out_{temp}C_vg8")
    load = published("dc_output.csv", f"lee2023_d_out_{temp}C_vg0")
    shift = threshold_shift(temp)
    if use_transfer:
        cold = published("dc_transfer.csv", "lee2023_e_tr_25C_vd1")
        at_1v = [at(p, 1.0) for p in family]
        shift += float(np.interp(5, cold[:, 1], cold[:, 0]) - np.interp(5, at_1v, gates))

    def current(vgs, vds):
        def cold(gate):
            return np.interp(gate, [0, *gates], [0, *(at(p, vds) for p in family)])

        scale = at(hot, vds) / max(cold(8 - threshold_shift(temp)), 1e-9)
        return cold(vgs - shift) * scale

    return current, lambda vds: at(load, vds)


def wang_curves(use_transfer):
    """Return the two currents of Wang at 25 C.

    Below a gate voltage of 3 V, the paper has only a transfer curve, at a drain voltage of 10 V.
    A curve then has the shape of the output curve at 3 V.
    """
    transfer = published("dc_transfer.csv", "wang2025_e_tr_25C_vd10")
    lowest = published("dc_output.csv", "wang2025_e_out_25C_vg3")
    highest = published("dc_output.csv", "wang2025_e_out_25C_vg10")
    load = published("dc_output.csv", "wang2025_d_out_25C_vg0")
    if use_transfer:
        gate = published("dc_transfer.csv", "wang2025_d_tr_25C_vd10")
        load = load * [1, at(gate, 0) / load[-1, 1]]

    def current(vgs, vds):
        if vgs > 9:  # Only the output low needs this. The paper gives 8.2 ohm mm.
            return min(vds / 8.2e-3, at(highest, max(vds, 4.25)))
        return at(transfer, vgs) * at(lowest, vds) / lowest[-1, 1]

    return current, lambda vds: at(load, vds)


def without_model():
    rows = []
    for case, setup in CASES.items():
        ratio = setup["widths"][0] / setup["widths"][1]
        for temp in setup["temps"] if case == "lee2023" else (25,):
            for vdd in [v for v in setup["supplies"] if v <= 10]:
                row = [case, vdd, temp]
                for other in (False, True):
                    curves = lee_curves(temp, other) if case == "lee2023" else wang_curves(other)
                    row += [f"{v:.3f}" for v in load_line(*curves, ratio, vdd)]
                rows.append(row)
    return rows


def write(name, head, rows):
    with open(FOLDER / name, "w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([head, *rows])


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--no-model", action="store_true", help="write only from_curves.csv")
    args = parser.parse_args()
    keys = ["case", "vdd_V", "temp_C"]
    names = ["vm_V", "vol_V", "vm_transfer_V", "vol_transfer_V"]
    write("from_curves.csv", [*keys, *names], without_model())
    if args.no_model:
        return
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    random = np.random.default_rng(1)
    shifts = random.normal(0, SIGMA_VTH, (PAIRS, 2))
    scales = np.clip(random.normal(1, SIGMA_CURRENT, (PAIRS, 2)), 0.5, 1.5)
    changes = [((0, 1), (0, 1))]  # The first inverter has the cards without a change.
    changes += [tuple(zip(a, b, strict=True)) for a, b in zip(shifts, scales, strict=True)]
    parts = [changes[i : i + GROUP] for i in range(0, len(changes), GROUP)]
    conditions = [(c, v, t) for c, s in CASES.items() for v in s["supplies"] for t in s["temps"]]
    jobs = [(c, p) for c in conditions for p in range(len(parts))]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = pool.map(lambda j: simulate(osdi, *j[0], parts[j[1]]), jobs)
        found = {}
        for (condition, _), (vin, vouts) in zip(jobs, results, strict=True):
            found.setdefault(condition, []).extend((vin, v) for v in vouts)
    levels, curves = [], []
    for condition, sweeps in found.items():
        values = [quantities(*s) for s in sweeps]
        row = [*condition]
        for q in QUANTITIES:
            spread = [v[q] for v in values[1:] if q in v]
            enough = len(spread) > 0.9 * PAIRS
            low, high = np.percentile(spread, [5, 95]) if enough else (None, None)
            row += ["" if v is None else f"{v:.4f}" for v in (values[0].get(q), low, high)]
        levels.append(row)
        vin, vout = sweeps[0]
        for x, y in zip(vin[::5], vout[::5], strict=True):
            curves.append([*condition, f"{x:.2f}", f"{y:.4f}"])
    names = [f"{q}{end}" for q in QUANTITIES for end in ("", "_p5", "_p95")]
    write("predicted.csv", [*keys, *names], levels)
    write("predicted_curves.csv", [*keys, "vin_V", "vout_V"], curves)


if __name__ == "__main__":
    main()
