#!/usr/bin/env python3
"""Compare each paper with itself: checks 1, 2, and 3 of protocol.md. No transistor model is used.

The script writes four files to this directory:

- checks_inverter.csv: the switching point and the output low, from the transistors and as published
- checks_curves.csv: the drain current of one transistor in its output and its transfer curves
- checks_load.csv: the load current that one gate and its switches ask for
- checks_method.csv: the error of the method itself, on artificial transistors
"""

import argparse
import csv
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "curves"
RUNS = 500
# One standard deviation of the position of a curve, as a part of the axis. compare_readings.py
# found 0.0005 for figures with vector graphics. We use ten times more, about one line width.
SIGMA = 0.005
LIMIT_VM, LIMIT_VOL, LIMIT_CURRENT = 0.19, 0.05, 0.10
METHODS = ("transfer", "smooth", "linear")


@lru_cache
def tables():
    """Return every curve as {name: sorted array of x and y}."""
    points = {}
    for name, x in (("dc_output", "vds_V"), ("dc_transfer", "vgs_V")):
        with open(DATA / f"{name}.csv", encoding="utf-8", newline="") as file:
            for r in csv.DictReader(file):
                points.setdefault(r["curve_id"], []).append((float(r[x]), float(r["id_A_per_m"])))
    with open(DATA / "circuit_transfer.csv", encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            points.setdefault(r["curve_id"], []).append((float(r["vin_V"]), float(r["vout_V"])))
    with open(HERE / "curves.csv", encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            # A p-channel transistor has negative voltages. We use their size.
            sign = -1 if r["paper"] == "yu2026ingan" and r["curve"].startswith("p_") else 1
            name = f"{r['paper']} {r['curve']}"
            points.setdefault(name, []).append((sign * float(r["x"]), float(r["y"])))
    return {name: np.array(sorted(p)) for name, p in points.items()}


def curve(name, output=False):
    points = tables()[name]
    if output:  # The current is zero without a drain voltage.
        points = np.vstack([[0, 0], points[points[:, 0] > 0.02]])
    return points


def extended(transfer):
    """Extend a transfer curve that starts at a large current: sqrt(current) falls in a line."""
    transfer = np.column_stack([transfer[:, 0], np.maximum(transfer[:, 1], 0)])
    x, root = transfer[:4, 0], np.sqrt(transfer[:4, 1])
    if transfer[0, 1] < 0.01 * transfer[:, 1].max():
        return transfer
    slope, offset = np.polyfit(x, root, 1)
    below = np.linspace(-offset / slope, x[0], 8, endpoint=False)
    return np.vstack([np.column_stack([below, (slope * below + offset) ** 2]), transfer])


class Transistor:
    """The current of a transistor per width, from its published curves only."""

    def __init__(self, outputs, transfer=None, method="transfer"):
        self.gates = sorted(outputs)
        self.outputs, self.method = outputs, method
        self.transfer = extended(transfer)

    def current(self, vgs, vds):
        at = [np.interp(vds, *self.outputs[g].T) for g in self.gates]
        if self.method == "transfer":
            shape = np.interp([vgs, *self.gates], *self.transfer.T)
            wanted, known = shape[0], np.maximum.accumulate(shape[1:])
            if vgs <= self.gates[0] or len(self.gates) == 1:
                return at[0] * wanted / max(known[0], 1e-9)
            return np.interp(wanted, known, at) if vgs < self.gates[-1] else at[-1]
        gates = [self.gates[0] - 1, *self.gates]
        values = [0, *at]
        if self.method == "linear":
            return np.interp(vgs, gates, values)
        root = PchipInterpolator(gates, np.sqrt(np.maximum.accumulate(np.maximum(values, 0))))
        return root(np.clip(vgs, gates[0], gates[-1])) ** 2


def load_line(switch, load, ratio, vdd):
    """Return the switching point and the output low. load(vin, v) is the current of the load."""
    result = []
    for gate in (lambda x: x, lambda x: vdd):
        low, high = 0.0, float(vdd)
        for _ in range(16):  # With more output voltage, the load gets weaker.
            x = (low + high) / 2
            strong = ratio * switch(gate(x), x) >= load(gate(x), vdd - x)
            low, high = (low, x) if strong else (x, high)
        result.append(high)
    return result


# ---------------------------------------------------------------- the papers


def family(pattern, gates):
    return {g: curve(pattern.format(str(g).replace(".", "p")), True) for g in gates}


def cases():
    """Return the inverters: name, curves, width ratio, supply, and the published result."""
    chen, nagy, yu = "chen2026cmoshemt ", "nagy2017inverter ", "yu2026ingan "
    result = []
    # beta of this paper is a ratio of currents. The two transistors have the same width.
    for depth, beta, low in (("6nm", 18.0, 0.13), ("7nm", 25.1, 0.08), ("8nm", 36.2, 0.07)):
        result.append({
            "case": f"chen2026cmoshemt, beta {beta}", "vdd": 5, "ratio": 1.0,
            "axes": (700, 50),
            "out": family(chen + "e_out_vg{}", range(2, 8)), "tr": curve(chen + "e_transfer"),
            "load": {0: curve(chen + f"d_out_{depth}", True)}, "vtc": chen + f"vtc_{depth}",
            "text_vol": low,
        })  # fmt: skip
    # The paper has no output curves of the switch. We use the transfer curve as if the switch were
    # saturated, so only the switching point is possible.
    switch = curve(nagy + "e_transfer")
    flat = np.array([[0, 0], [1.0, np.interp(3, *switch.T)], [6, np.interp(3, *switch.T)]])
    result.append({
        "case": "nagy2017inverter", "vdd": 4, "axes": (100, 180), "ratio": 2.0,
        "out": {3: flat}, "tr": switch,
        "load": {0: curve(nagy + "d_out", True)}, "vtc": nagy + "vtc",
    })  # fmt: skip
    result.append({
        "case": "yu2026ingan", "vdd": 6, "axes": (400, 20), "ratio": 0.1,
        "out": family(yu + "n_out_vg{}", (2, 3, 5, 6)), "tr": curve(yu + "n_transfer"),
        "load": family(yu + "p_out_vg{}", (4, 5, 6)), "load_tr": curve(yu + "p_transfer"),
        "vtc": yu + "vtc", "text_vol": 0.0,
    })  # fmt: skip
    result.append({
        "case": "yuan2022thesis, 25 C", "vdd": 5, "ratio": 3.0, "axes": (300, 350),
        "out": family("yuan2022_e_out_25C_vg{}", (1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5)),
        "tr": curve("yuan2022_e_tr_25C_vd0p5"), "vtc": "yuan2022_inverter_25C",
        "load": {0: curve("yuan2022_d_out_25C_vg0", True)}, "known": True,
    })  # fmt: skip
    result.append({
        "case": "yuan2022thesis, 300 C", "vdd": 5, "ratio": 3.0, "axes": (100, 130),
        "out": family("yuan2022_e_out_300C_vg{}", (3, 4, 5)),
        "tr": curve("yuan2022_e_tr_300C_vd3"), "known": True,
        "load": {0: curve("yuan2022_d_load_300C", True)}, "vtc": "yuan2022_inverter_ED_300C",
    })  # fmt: skip
    result.append({
        "case": "lee2023mishemt, 25 C", "vdd": 5, "ratio": 17.6, "axes": (250, 500),
        "out": family("lee2023_e_out_25C_vg{}", range(1, 9)), "tr": curve("lee2023_e_tr_25C_vd1"),
        "load": {0: curve("lee2023_d_out_25C_vg0", True)}, "vtc": "lee2023_inverter_25C",
        "known": True,
    })  # fmt: skip
    # The curve at 3 V starts at a drain voltage of 4 V. Below, it has the shape of the 4 V curve.
    # The curve at 10 V starts at 4.25 V. It gets one point from the on-resistance, 8.2 ohm mm.
    switch = family("wang2025_e_out_25C_vg{}", range(3, 11))
    shape = switch[4][switch[4][:, 0] < 4]
    shape = shape * [1, switch[3][1, 1] / np.interp(4, *switch[4].T)]
    switch[3] = np.vstack([shape, switch[3][1:]])
    switch[10] = np.vstack([[0, 0], [0.5, 0.5 / 8.2e-3], switch[10][1:]])
    result.append({
        "case": "wang2025trigate, 25 C", "vdd": 10, "ratio": 10.0, "axes": (500, 600),
        "out": switch,
        "tr": curve("wang2025_e_tr_25C_vd10"), "vtc": "wang2025_inverter_25C", "known": True,
        "load": {0: curve("wang2025_d_out_25C_vg0", True)},
    })  # fmt: skip
    load = np.vstack([curve("jia2021_d_out_25C_vg0_low", True), curve("jia2021_d_out_25C_vg0")])
    published = HERE.parent / "validation" / "published_inverters.csv"
    with open(published, encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            if r["temp_C"] == "25":  # The ratio in the paper is W/L of switch and load.
                ratio = float(r["beta_ratio"]) * 1.8 / 1.5
                result.append({
                    "case": f"jia2021inverter, {r['case']}", "vdd": float(r["vdd_V"]),
                    "ratio": ratio, "out": family("jia2021_e_out_25C_vg{}", range(2, 8)),
                    "axes": (300, 400), "tr": curve("jia2021_e_tr_25C_vd10"),
                    "load": {0: load}, "known": True,
                    "vtc": (float(r["vm_V"]), float(r["vol_V"])),
                })  # fmt: skip
    return result


def published(vtc, vdd):
    """Return the switching point and the output low of the published inverter."""
    if isinstance(vtc, tuple):
        return vtc
    x, y = curve(vtc).T
    i = int(np.argmax(y - x <= 0))
    a, b = y[i - 1] - x[i - 1], x[i] - y[i]
    return x[i - 1] + (x[i] - x[i - 1]) * a / (a + b), float(np.interp(vdd, x, y))


def moved(points, random, axis=None):
    """Move a curve by one reading error in x and in y. axis is the length of the y axis."""
    if random is None:
        return points
    dx, dy = random.normal(0, SIGMA, 2)
    positive = points[points[:, 1] > 0, 1]
    decades = np.log10(positive.max() / positive.min())
    new = points + [dx * np.ptp(points[:, 0]), 0]
    if axis is None and decades > 4:  # a figure with a logarithmic axis
        new[:, 1] *= 10 ** (dy * decades)
    else:
        new[:, 1] += dy * (axis or positive.max())
    new[:, 1] = np.maximum(new[:, 1], 0)
    return np.vstack([[0, 0], new[1:]]) if not points[0].any() else new


def solve(case, method, random=None):
    axes = case["axes"]
    out = {g: moved(p, random, axes[0]) for g, p in case["out"].items()}
    switch = Transistor(out, moved(case["tr"], random), method)
    load = {g: moved(p, random, axes[1]) for g, p in case["load"].items()}
    if "load_tr" in case:
        pull = Transistor(load, moved(case["load_tr"], random), method)
        return load_line(
            switch.current, lambda vin, v: pull.current(case["vdd"] - vin, v),
            case["ratio"], case["vdd"],
        )  # fmt: skip
    points = load[0]
    return load_line(
        switch.current, lambda _, v: np.interp(v, *points.T), case["ratio"], case["vdd"]
    )


def verdict(difference, interval, limit):
    """Agree if the difference is inside the limit, or if the interval contains zero."""
    return "agrees" if abs(difference) <= limit or interval[0] <= 0 <= interval[1] else "differs"


def linear_from(case):
    """Return the drain voltage of the first point of the switch at the largest gate voltage."""
    gate = min((g for g in case["out"] if g >= case["vdd"]), default=max(case["out"]))
    return case["out"][gate][1, 0]


def below_curves(case, vm):
    """Return True if the switching point is below the first point of the transfer curve."""
    x, y = case["tr"].T
    return bool(vm < x[0] and y[0] > 0.01 * y.max())


def check_inverters():
    rows = []
    for case in cases():
        random = np.random.default_rng(1)
        vm, vol = published(case["vtc"], case["vdd"])
        target = vm, case.get("text_vol", vol)  # A number in the text is better than our reading.
        runs = np.array([solve(case, "transfer", random) for _ in range(RUNS)])
        runs = runs - target + random.normal(0, SIGMA * case["vdd"], runs.shape)
        values = {m: solve(case, m) for m in METHODS}
        for i, (quantity, limit) in enumerate((("vm_V", LIMIT_VM), ("vol_V", LIMIT_VOL))):
            if i and linear_from(case) > 0.6:  # no points where the output low is
                continue
            found = values["transfer"][i]
            interval = np.percentile(runs[:, i], [2.5, 97.5])
            rows.append([
                case["case"], "earlier" if case.get("known") else "new", quantity,
                f"{target[i]:.3f}", *(f"{values[m][i]:.3f}" for m in METHODS),
                f"{found - target[i]:+.3f}", *(f"{v:+.3f}" for v in interval),
                f"{(found - target[i]) / case['vdd']:+.3f}",
                verdict(found - target[i], interval, limit),
                "extended" if not i and below_curves(case, found) else "",
            ])  # fmt: skip
    return rows


# ---------------------------------------------------------------- output and transfer curves

PAIRS = (  # name, transfer curve, its drain voltage, output curves, gate voltages
    # zhu2023nand does not give the drain voltage of its transfer curves. We take the supply.
    ("zhu2023nand, dual gate", "zhu2023nand dg_transfer", 9, "zhu2023nand dg_out_vg{}",
     (1, 3, 5, 7, 9)),
    ("zhu2023nand, two switches", "zhu2023nand dd_transfer", 9, "zhu2023nand dd_out_vg{}",
     (1, 3, 5, 7, 9)),
    ("chen2026cmoshemt, switch", "chen2026cmoshemt e_transfer", 10,
     "chen2026cmoshemt e_out_vg{}", (2, 3, 4, 5, 6, 7)),
    ("chen2026cmoshemt, load", "chen2026cmoshemt d_transfer", 5,
     "chen2026cmoshemt d_out_6nm", (0,)),
    ("nagy2017inverter, load", "nagy2017inverter d_transfer", 4, "nagy2017inverter d_out", (0,)),
    ("yu2026ingan, n-channel", "yu2026ingan n_transfer", 6, "yu2026ingan n_out_vg{}", (2, 3, 5, 6)),
    ("yu2026ingan, p-channel", "yu2026ingan p_transfer", 6, "yu2026ingan p_out_vg{}",
     (4, 5, 6, 10)),
    ("yuan2022thesis, switch", "yuan2022_e_tr_25C_vd3", 3, "yuan2022_e_out_25C_vg{}",
     (2.5, 3, 3.5, 4)),
    ("yuan2022thesis, switch, 300 C", "yuan2022_e_tr_300C_vd3", 3, "yuan2022_e_out_300C_vg{}",
     (3, 4)),
    ("yuan2022thesis, load", "yuan2022_d_tr_25C_vd0p5", 0.5, "yuan2022_d_out_25C_vg{}",
     (0, 0.5, 1)),
    ("lee2023mishemt, switch", "lee2023_e_tr_25C_vd1", 1, "lee2023_e_out_25C_vg{}",
     tuple(range(1, 9))),
    ("lee2023mishemt, load", "lee2023_d_tr_25C_vd1", 1, "lee2023_d_out_25C_vg{}",
     (-12, -10, -8, -6, -4, -2, 0)),
    ("wang2025trigate, switch", "wang2025_e_tr_25C_vd10", 9.75, "wang2025_e_out_25C_vg{}",
     (3, 4, 5, 6, 7, 8, 9)),
    ("wang2025trigate, load", "wang2025_d_tr_25C_vd10", 9.75, "wang2025_d_out_25C_vg{}",
     (-1, 0, 1, 2, 3)),
    ("jia2021inverter, switch", "jia2021_e_tr_25C_vd10", 9.75, "jia2021_e_out_25C_vg{}",
     (2, 4, 5)),
    ("jia2021inverter, switch, 200 C", "jia2021_e_tr_200C_vd10", 9.5, "jia2021_e_out_200C_vg{}",
     (2, 3, 4, 5)),
    ("jia2021inverter, load", "jia2021_d_tr_25C_vd10", 9.75, "jia2021_d_out_25C_vg{}",
     (-10, -8, -6, -4, -2, 0, 2)),
)  # fmt: skip


def check_curves():
    rows = []
    for name, transfer, vds, pattern, gates in PAIRS:
        points = curve(transfer)
        pairs = []
        for gate in gates:
            label = f"m{-gate}" if gate < 0 else str(gate).replace(".", "p")
            output = np.interp(vds, *curve(pattern.format(label), True).T)
            pairs.append((gate, output, np.interp(gate, *points.T)))
        # A small current has a large relative error, so it does not count.
        largest = max(max(p[1:]) for p in pairs)
        used = [p for p in pairs if max(p[1:]) >= 0.1 * largest]
        middle = float(np.median([abs(t / o - 1) for _, o, t in used]))
        result = "agrees" if middle <= LIMIT_CURRENT else "differs"
        for gate, output, value in used:
            rows.append([
                name, gate, vds, f"{output:.4g}", f"{value:.4g}", f"{value / output:.2f}",
                f"{middle:.2f}", result,
            ])  # fmt: skip
    return rows


def implied_load():
    """Return the load current of zhu2023nand that its gate and its switches ask for.

    The paper has no curve of the load. The switches are 200 um wide, and the load is 5 um wide.
    """
    rows = []
    for name in ("dg", "dd"):
        gate = curve(f"zhu2023nand {name}_vtc")
        for vin in (3, 5, 7, 9):
            vout = float(np.interp(vin, *gate.T))
            current = float(np.interp(vout, *curve(f"zhu2023nand {name}_out_vg{vin}", True).T))
            rows.append([
                f"zhu2023nand {name}", vin, f"{vout:.2f}", f"{9 - vout:.2f}",
                f"{0.2 * current:.2f}", f"{40 * current:.0f}",
            ])  # fmt: skip
    return rows


# ---------------------------------------------------------------- the method itself


def artificial(vgs, vds, threshold, strength, knee):
    """Return the current of a simple artificial transistor with a soft threshold."""
    drive = 0.15 * np.logaddexp(0, (np.asarray(vgs, float) - threshold) / 0.15)
    top = strength * drive**2 / (1 + 0.35 * drive)
    return top * np.tanh(vds / (knee * (0.4 + 0.5 * drive))) * (1 + 0.01 * vds)


def check_method():
    """Compare each interpolation with the known answer, for gate steps of 0.5 V and 1 V."""
    rows = []
    vds = np.linspace(0, 10, 41)
    fine = np.linspace(-1, 10, 111)
    random = np.random.default_rng(2)
    for step in (0.5, 1.0):
        errors = {m: [] for m in METHODS}
        for _ in range(200):
            threshold, knee = random.uniform(0.8, 2.5), random.uniform(0.7, 1.3)
            ratio, vdd = random.uniform(5, 30), random.uniform(4, 8)
            gates = np.arange(np.ceil(threshold / step) * step, 10.01, step)
            switch = {
                g: np.column_stack([vds, artificial(g, vds, threshold, 60, knee)]) for g in gates
            }
            transfer = np.column_stack([fine, artificial(fine, 5.0, threshold, 60, knee)])
            load = np.column_stack([vds, 100 * np.tanh(vds / 2)])

            def pull(_, v, load=load):
                return np.interp(v, *load.T)

            def exact(g, v, threshold=threshold, knee=knee):
                return artificial(g, v, threshold, 60, knee)

            truth = load_line(exact, pull, ratio, vdd)
            for method in METHODS:
                found = load_line(Transistor(switch, transfer, method).current, pull, ratio, vdd)
                errors[method].append(np.subtract(found, truth))
        for method, values in errors.items():
            for i, quantity in enumerate(("vm_V", "vol_V")):
                column = np.array(values)[:, i]
                rows.append([
                    method, step, quantity, f"{column.mean():+.3f}",
                    f"{np.percentile(abs(column), 95):.3f}",
                ])  # fmt: skip
    return rows


def write(name, head, rows):
    with open(HERE / name, "w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([head, *rows])
    print(f"\n{name}\n" + "\n".join("  ".join(str(v) for v in r) for r in [head, *rows]))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.parse_args()
    write(
        "checks_method.csv", ["method", "gate_step_V", "quantity", "mean_error", "error_p95"],
        check_method(),
    )  # fmt: skip
    write(
        "checks_curves.csv",
        ["transistor", "vgs_V", "vds_V", "output_curve_A_per_m", "transfer_curve_A_per_m",
         "ratio", "median_difference", "result"], check_curves(),
    )  # fmt: skip
    write(
        "checks_load.csv",
        ["gate", "vin_V", "vout_V", "load_voltage_V", "load_current_mA", "load_mA_per_mm"],
        implied_load(),
    )  # fmt: skip
    write(
        "checks_inverter.csv",
        ["case", "group", "quantity", "published", *METHODS, "difference", "low", "high",
         "difference_per_vdd", "result", "note"], check_inverters(),
    )  # fmt: skip


if __name__ == "__main__":
    main()
