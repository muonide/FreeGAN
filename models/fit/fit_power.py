#!/usr/bin/env python3
"""Make the card of the 100 V power transistor, hemt_p.

No public source has the curves of a 100 V transistor with a known layout. So this script fits two
other transistors of the same process, and joins the results:

1. The gate region comes from the current of the low-voltage transistor. fit.py does this fit.
2. The capacitances of the drain region, with its field plates, come from the 200 V transistor.
3. hemt_p has both, with the drain length of the published 100 V transistor.

The settings are in power_targets.yaml. First compile the model with models/mvsg/build.sh.
"""

import argparse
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
TITLE = "100 V e-mode power HEMT, typical, from the curves of you2019mvsg"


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


def currents(card, length, vgs, voltages, osdi, temp=25):
    """Return the drain current in A/m at each drain voltage."""
    lines, device = model(card, length, temp)
    lines += [f"Vg g 0 {vgs}", "Vd d 0 0", f"N1 d g 0 0 t {device}", "Rt t 0 1e9"]
    stop = max(voltages)
    table = run(lines, [(f"dc Vd 0 {stop:g} {stop / 500:g}", ["i(Vd)"])], osdi, temp)[0]
    return np.interp(voltages, table[:, 0], -table[:, 1] / fit.WIDTH)


def on_resistance(card, length, vgs, osdi, temp=25):
    """Return the on-resistance in ohm*mm at a drain voltage of 0.1 V."""
    return 0.1 / float(currents(card, length, vgs, [0.1], osdi, temp)[0]) * 1e3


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


def plot(voltages, target, found, hot, path):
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
    for (temp, x, paper, got), color in zip(hot, (fit.BLUE, fit.RED), strict=True):
        right.plot(x[::3], paper[::3], "o", ms=3, mfc="none", color=color)
        right.plot(x, got, "-", lw=1.2, color=color, label=f"{temp} °C, not fitted")
    right.set_xlabel("$V_{DS}$ (V)")
    right.set_ylabel("$I_D$ (A/m) at $V_{GS}$ = 7 V")
    for ax in (left, right):
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    figure.suptitle("200 V transistor: circles = paper, lines = MVSG")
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
            fit.plot("low-voltage transistor", target, curves, values, args.out / "gate_region.png")
            result = {"gate_region": report}
            summary.write_text(json.dumps(result, indent=2) + "\n")
        gate |= target["assumed"]
        final, at_limit, voltages, paper, found = fit_drain(gate, length, drain, osdi, pool)

    card_200v = with_drain(gate, drain["lgd_200v"], final)
    card_100v = with_drain(gate, drain["lgd_100v"], final)
    hot = []
    for temp in drain["hot_curves"]:
        name = f"you2019_hv_out_{temp}C_vg7"
        _, x, y = fit.read_curves("dc_output.csv", "vds_V", "id_A_per_m", [name])[name]
        hot.append((temp, x, y, currents(card_200v, length, 7, x, osdi, temp)))
    errors = found / paper - 1
    result["drain_region"] = {
        "free": final,
        "at_limit": at_limit,
        "rms_percent": {
            n: 100 * float(np.sqrt(np.mean(errors[:, i] ** 2))) for i, n in enumerate(CAPACITANCES)
        },
        "output_200v_rms_percent": {
            str(t): 100 * float(np.sqrt(np.mean((got / y - 1) ** 2))) for t, _, y, got in hot
        },
    }
    checks = {}
    for name, card in (("200v", card_200v), ("100v", card_100v)):
        checks[name] = {
            f"ron_ohm_mm_vgs{vgs}_{temp}C": on_resistance(card, length, vgs, osdi, temp)
            for vgs in (5, 7)
            for temp in (25, 150)
        }
        for v, row in zip((20, 50), capacitances(card, length, [20, 50], osdi), strict=True):
            checks[name] |= {
                f"{n}_pF_mm_{v}V": 1e9 * c for n, c in zip(CAPACITANCES, row, strict=True)
            }
        x = np.linspace(0, 50, 101)
        rows = capacitances(card, length, x, osdi)
        checks[name]["qoss_pC_mm_50V"] = 1e9 * float(np.trapezoid(rows[:, 1] + rows[:, 2], x))
    result["checks"] = checks
    result = json.loads(json.dumps(result), parse_float=lambda s: float(f"{float(s):.4g}"))
    summary.write_text(json.dumps(result, indent=2, sort_keys=False) + "\n")
    print(json.dumps(result["drain_region"] | result["checks"], indent=1))
    plot(voltages, paper, found, hot, args.out / "drain_region.png")
    fit.write_card(CARD, {"title": TITLE, "length": length}, card_100v, args.cards)
    for path in args.cards.glob(f"*/{CARD}.lib"):
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("models/fit/fit.py", "models/fit/fit_power.py"), "utf-8")


if __name__ == "__main__":
    main()
