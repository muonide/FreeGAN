#!/usr/bin/env python3
"""Make the card of the 100 V power transistor, hemt_p.

No public source has the curves of a 100 V transistor with a known layout. So this script fits a
200 V transistor of the same process, and shortens its drain region:

1. The gate region comes from the current of the 200 V transistor. fit.py does this fit.
2. The capacitances of the drain region, with its field plates, come from the same transistor.
3. hemt_p has both, with the drain length of the published 100 V transistor.
4. The published values of other transistors are checks. The fit does not use them.

The settings are in power_targets.yaml. First compile the model with models/mvsg/build.sh.
"""

import argparse
import csv
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fit
import numpy as np
import yaml
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
CAPACITANCES = ("cgs", "cds", "cgd")
CARD = "hemt_p"
TESTED = HERE.parents[1] / "validation" / "gate_driver" / "tested_transistor.csv"
TITLE = "100 V e-mode power HEMT, typical, from the curves of a 200 V transistor"


def with_drain(card, lgd, values):
    """Return the card with this drain length and these outer capacitances."""
    return card | values | {"lgd": lgd}


def run(lines, analyses, osdi, temp=25):
    """Run ngspice, and return one table for each (analysis, outputs)."""
    with tempfile.TemporaryDirectory() as folder:
        deck = ["* power transistor", *lines, f".options temp={temp} reltol=1e-4", ".control"]
        deck += [f"pre_osdi {osdi}", "set wr_singlescale", "set numdgt=10"]
        for i, (analysis, outputs) in enumerate(analyses):
            deck += [analysis, f"wrdata out{i}.txt {' '.join(outputs)}"]
        Path(folder, "deck.cir").write_text("\n".join([*deck, ".endc", ".end", ""]))
        subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True, timeout=60)
        return [np.loadtxt(Path(folder, f"out{i}.txt"), ndmin=2) for i in range(len(analyses))]


def model(card, length, temp=25):
    return [fit.model_line(card, temp, {})], f"m1 w={fit.WIDTH} l={length}"


def capacitances(card, length, voltages, osdi):
    """Return cgs, cds, and cgd at VGS = 0 in F/m, one row for each drain voltage."""
    # One transistor has the AC signal on the drain, and one has it on the gate.
    lines, device = model(card, length)
    lines += ["Va a 0 0 ac 1", "Vb b 0 0", f"Na a b 0 0 ta {device}", "Rta ta 0 1e9"]
    lines += ["Vc c 0 0", "Ve e 0 0 ac 1", f"Nb c e 0 0 tb {device}", "Rtb tb 0 1e9"]
    outputs = ["imag(i(Va))", "imag(i(Vb))", "imag(i(Ve))"]
    analyses = [
        (f"alter Va dc = {v:.6g}\nalter Vc dc = {v:.6g}\nac lin 1 100k 100k", outputs)
        for v in voltages
    ]
    tables = run(lines, analyses, osdi)
    c = np.array([t[0, 1:] for t in tables]) / (2 * np.pi * 1e5 * fit.WIDTH)
    coss, crss, ciss = -c[:, 0], c[:, 1], -c[:, 2]
    return np.array([ciss - crss, coss - crss, crss]).T


def currents(card, length, vgs, vds, osdi, temp=25):
    """Return the drain current in A/m. One of the two voltages is a list."""
    lines, device = model(card, length, temp)
    lines += [f"Vg g 0 {np.max(vgs)}", f"Vd d 0 {np.max(vds)}"]
    lines += [f"N1 d g 0 0 t {device}", "Rt t 0 1e9"]
    source, x = ("Vg", vgs) if np.ndim(vgs) else ("Vd", vds)
    stop = max(x)
    table = run(lines, [(f"dc {source} 0 {stop:g} {stop / 500:g}", ["i(Vd)"])], osdi, temp)[0]
    return np.interp(x, table[:, 0], -table[:, 1] / fit.WIDTH)


def on_resistance(card, length, vgs, osdi, temp=25):
    """Return the on-resistance in ohm*mm at a drain voltage of 0.1 V."""
    return 0.1 / float(currents(card, length, vgs, [0.1], osdi, temp)[0]) * 1e3


def threshold(card, length, osdi, temp=25):
    """Return the threshold voltage at the largest transconductance and a drain voltage of 0.1 V."""
    x = np.arange(0.5, 6, 0.05)
    return fit.threshold(x, currents(card, length, x, 0.1, osdi, temp))


def small_current_threshold(card, length, osdi):
    """Return the gate voltage at 10 uA/mm, for a drain voltage of 0.1 V."""
    x = np.arange(0.5, 4, 0.01)
    current = np.maximum.accumulate(currents(card, length, x, 0.1, osdi))
    return float(np.interp(np.log(1e-2), np.log(np.maximum(current, 1e-9)), x))


def tested_transistor(card, length, osdi):
    """Return the published and the simulated current of another transistor, in A at 5 V."""
    width = 0.15  # m. The curves are in yamashita2018driver, Fig. 8.
    with open(TESTED, encoding="utf-8") as file:
        rows = [[float(x) for x in row.values()] for row in csv.DictReader(file)]
    x, paper = np.array([(vgs, current) for vds, vgs, current in rows if vds == 5]).T
    found = currents(card, length, x, 5, osdi) * width
    return {f"vgs{v:g}": [a, float(b)] for v, a, b in zip(x, paper, found, strict=True)}


def gate_charge(card, length, voltages, vds, osdi):
    """Return the gate charge in C/m at each gate voltage, from the current of a slow ramp."""
    lines, device = model(card | {"igmod": 0}, length)
    stop = max(voltages)
    lines += [f"Vg g 0 pwl(0 0 1u {stop:g})", f"Vd d 0 {vds}", f"N1 d g 0 0 t {device}"]
    lines += ["Rt t 0 1e9"]
    table = run(lines, [("tran 1n 1u 0 1n", ["i(Vg)"])], osdi)[0]
    time, current = table[:, 0], -table[:, 1] / fit.WIDTH
    charge = np.concatenate([[0], np.cumsum(np.diff(time) * (current[1:] + current[:-1]) / 2)])
    return np.interp(voltages, time * stop / 1e-6, charge)


def slope_ratio(x, y):
    """Return the slope of a gate charge curve above 3 V, divided by the slope below 2 V."""
    low, high = x < 2, x > 3
    return float(np.polyfit(x[high], y[high], 1)[0] / np.polyfit(x[low], y[low], 1)[0])


def fit_drain(card, length, drain, osdi, pool):
    """Fit the outer capacitances to those of the 200 V transistor."""
    curves = fit.read_curves("drain_cv.csv", "vds_V", "c_F_per_m", drain["curves"])
    voltages = next(iter(curves.values()))[1]
    target = np.array([curves[c][2] for c in drain["curves"]]).T
    names = list(drain["free"])
    spec = np.array([drain["free"][n][:3] for n in names], dtype=float)
    logs = np.array([len(drain["free"][n]) > 3 for n in names])
    spec[logs] = np.log10(spec[logs])
    first, low, high = spec.T

    def values(u):
        x = low + u * (high - low)
        return dict(zip(names, map(float, np.where(logs, 10.0**x, x)), strict=True))

    def residual(u):
        trial = with_drain(card, drain["lgd_200v"], values(u))
        try:
            found = capacitances(trial, length, voltages, osdi)
            return np.log(np.maximum(found, 1e-14) / target).ravel()
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
            return np.full(target.size, 3.0)

    def jacobian(u):
        step = np.where(u < 0.5, 3e-3, -3e-3)
        base, *rest = pool.map(residual, [u, *(u + np.diag(step))])
        return np.array([(r - base) / s for r, s in zip(rest, step, strict=True)]).T

    start = (first - low) / (high - low)
    result = least_squares(residual, start, jac=jacobian, bounds=(0, 1), max_nfev=40, ftol=1e-4)
    final = {n: float(f"{v:.4g}") for n, v in values(result.x).items()}
    at_limit = [n for n, u in zip(names, result.x, strict=True) if min(u, 1 - u) < 0.01]
    found = capacitances(with_drain(card, drain["lgd_200v"], final), length, voltages, osdi)
    return final, at_limit, voltages, target, found


def plot(voltages, target, found, charge, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, (left, right) = plt.subplots(1, 2, figsize=(9, 3.8))
    for i, (name, color) in enumerate(
        zip(CAPACITANCES, (fit.BLUE, fit.TEAL, fit.RED), strict=True)
    ):
        label = f"$C_{{{name[1:].upper()}}}$"
        left.semilogy(voltages, target[:, i] * 1e9, "o", ms=3, mfc="none", color=color)
        left.semilogy(voltages, found[:, i] * 1e9, "-", lw=1.2, color=color, label=label)
    left.set_xlabel("$V_{DS}$ (V)")
    left.set_ylabel("Capacitance (pF/mm)")
    # The paper does not give the width, so both curves are divided by their value at 2 V.
    x, paper, got = charge
    right.plot(x, paper / np.interp(2, x, paper), "o", ms=3, mfc="none", color=fit.BLUE)
    right.plot(x, got / np.interp(2, x, got), "-", lw=1.2, color=fit.BLUE)
    right.set_xlabel("$V_{GS}$ (V)")
    right.set_ylabel("Gate charge / its value at 2 V")
    left.legend(fontsize=8)
    for ax in (left, right):
        ax.grid(alpha=0.3)
    left.set_title("200 V transistor, $V_{GS}$ = 0 V", fontsize=10)
    right.set_title("100 V transistor, $V_{DS}$ = 0 V", fontsize=10)
    figure.suptitle("Circles = paper, lines = MVSG")
    figure.tight_layout()
    figure.savefig(path, dpi=110)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    parser.add_argument("--reuse", action="store_true", help="keep the gate region of the last fit")
    parser.add_argument("--out", type=Path, default=HERE / "power", help="directory for results")
    parser.add_argument("--cards", type=Path, default=HERE.parent / "cards")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    if not osdi.exists():
        parser.error(f"{osdi} does not exist. Run models/mvsg/build.sh first.")
    os.environ["OMP_NUM_THREADS"] = "1"
    settings = yaml.safe_load((HERE / "power_targets.yaml").read_text(encoding="utf-8"))
    target, drain = settings["gate_region"], settings["drain_region"]
    length = target["length"]
    args.out.mkdir(parents=True, exist_ok=True)
    summary = args.out / "summary.json"
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.reuse:
            result = json.loads(summary.read_text())
            gate = fit.make_card(
                target, list(target["free"]), result["gate_region"]["free"].values()
            )
        else:
            gate, curves, at_limit = fit.fit(target, osdi, pool, starts=2, seed=1)
            report, values = fit.summarize(target, gate, curves, at_limit, osdi)
            fit.plot("200 V transistor", target, curves, values, args.out / "gate_region.png")
            result = {"gate_region": report}
            summary.write_text(json.dumps(result, indent=2) + "\n")
        final, at_limit, voltages, paper, found = fit_drain(gate, length, drain, osdi, pool)

    card_200v = with_drain(gate, drain["lgd_200v"], final)
    card_100v = with_drain(gate, drain["lgd_100v"], final)
    errors = found / paper - 1
    result["drain_region"] = {
        "free": final,
        "at_limit": at_limit,
        "rms_percent": {
            n: 100 * float(np.sqrt(np.mean(errors[:, i] ** 2))) for i, n in enumerate(CAPACITANCES)
        },
    }
    checks = {}
    for name, card in (("200v", card_200v), ("100v", card_100v)):
        checks[name] = {
            f"ron_ohm_mm_vgs{vgs}_{temp}C": on_resistance(card, length, vgs, osdi, temp)
            for vgs in (5, 7)
            for temp in (25, 150)
        }
        checks[name] |= {f"vth_V_{t}C": threshold(card, length, osdi, t) for t in (25, 150)}
        for v, row in zip((20, 50), capacitances(card, length, [20, 50], osdi), strict=True):
            checks[name] |= {
                f"{n}_pF_mm_{v}V": 1e9 * c for n, c in zip(CAPACITANCES, row, strict=True)
            }
        x = np.linspace(0, 50, 101)
        rows = capacitances(card, length, x, osdi)
        checks[name]["qoss_pC_mm_50V"] = 1e9 * float(np.trapezoid(rows[:, 1] + rows[:, 2], x))
    checks["200v"]["vth_V_10uA_mm"] = small_current_threshold(card_200v, length, osdi)
    checks["id_A_150mm_5V"] = tested_transistor(card_200v, length, osdi)
    name = "hirata2026_hv_qg_short"
    _, x, measured = fit.read_curves("gate_charge.csv", "vgs_V", "qg_nC", [name])[name]
    charge = x, measured, gate_charge(card_100v, length, x, 0, osdi)
    result["gate_charge_slope_ratio"] = {
        "published": slope_ratio(x, measured), "100v": slope_ratio(x, charge[2])
    }  # fmt: skip
    result["checks"] = checks
    result = json.loads(json.dumps(result), parse_float=lambda s: float(f"{float(s):.4g}"))
    summary.write_text(json.dumps(result, indent=2, sort_keys=False) + "\n")
    print(json.dumps(result["drain_region"] | result["checks"], indent=1))
    plot(voltages, paper, found, charge, args.out / "drain_region.png")
    fit.write_card(CARD, {"title": TITLE, "length": length}, card_100v, args.cards)
    for path in args.cards.glob(f"*/{CARD}.lib"):
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("models/fit/fit.py", "models/fit/fit_power.py"), "utf-8")


if __name__ == "__main__":
    main()
