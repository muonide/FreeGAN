#!/usr/bin/env python3
"""Fit MVSG model cards to the curves in data/curves/.

The script reads targets.yaml, runs ngspice for each trial card, and writes the cards to
models/cards/, and summary.json and one plot for each target to models/fit/.
The same input gives the same cards. First compile the model with models/mvsg/build.sh.
"""

import argparse
import csv
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import yaml
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
CURVES = HERE.parents[1] / "data" / "curves"
WIDTH = 1e-3  # The fit uses a 1 mm wide device. All cards are per meter of width.
ON_STATE = 0.05  # The on state is the current above this fraction of the largest current.
WEIGHTS = {"on": 1.0, "subthreshold": 0.15, "gate": 0.3, "cv": 1.0, "threshold": 0.5}
GATE = ("ijs", "vjg", "pg_params", "vgsats", "fracs", "irecs", "pgsrecs")


# ---------------------------------------------------------------- measured curves


def read_curves(name, x, y, ids):
    """Return {curve_id: (first row, x, y)} for these curves, sorted by x."""
    rows = {}
    with open(CURVES / name, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["curve_id"] in ids:
                rows.setdefault(row["curve_id"], []).append(row)
    missing = set(ids) - set(rows)
    if missing:
        raise SystemExit(f"{name} does not have these curves: {sorted(missing)}")
    curves = {}
    for curve in ids:
        points = np.array(sorted((float(r[x]), float(r[y])) for r in rows[curve]))
        curves[curve] = rows[curve][0], points[:, 0], points[:, 1]
    return curves


def measured(target):
    """Return the curves of one target as a list of dictionaries."""
    kinds = {
        "transfer": ("dc_transfer.csv", "vgs_V", "id_A_per_m", "vds_V"),
        "output": ("dc_output.csv", "vds_V", "id_A_per_m", "vgs_V"),
        "gate": ("gate_current.csv", "vgs_V", "ig_abs_A_per_m", "vds_V"),
        "cv": ("gate_cv.csv", "vgs_V", "c_F_per_m2", None),
    }
    result = []
    for kind, (name, x, y, bias) in kinds.items():
        ids = target["curves"].get(kind, [])
        for curve, (row, xs, ys) in read_curves(name, x, y, ids).items():
            floor = target.get("gate_floor", 0) if kind == "gate" else target.get("floor", 1e-5)
            fixed = float(row[bias] or 0) if bias else 0.0
            if kind == "transfer":
                use = xs <= target.get("transfer_max", np.inf)
                xs, ys = xs[use], ys[use]
            result.append(
                {"id": curve, "kind": kind, "temp": float(row["temp_C"]), "bias": fixed,
                 "x": xs, "y": ys, "floor": floor}
            )  # fmt: skip
    return result


# ---------------------------------------------------------------- simulation


def at_temperature(card, temp):
    """Replace tss, the temperature coefficient of the swing, by its effect on ss.

    MVSG 3.2.0 keeps ss constant over temperature, but the swing of a transistor grows with the
    thermal voltage. alpha stays constant, because MVSG multiplies it with the thermal voltage.
    """
    card = dict(card)
    card["ss"] *= 1 + card.pop("tss", 0) * (temp - card["tnom"])
    return card


def model_line(card, temp, overrides):
    card = at_temperature(card, temp)
    values = card | {"rth": card["rth"] / WIDTH, "cth": card["cth"] * WIDTH}
    values["minc"] = card["minc"] * WIDTH
    values |= overrides
    return ".model m1 mvsg_cmc " + " ".join(f"{k}={v:.8g}" for k, v in values.items())


def deck(card, length, folder, curves, overrides):
    """Write one netlist per temperature and kind. Each curve has its own transistor.

    Return the output table and the ngspice commands.
    """
    kind, temp = curves[0]["kind"], curves[0]["temp"]
    lines = [f"* {kind}", model_line(card, temp, overrides), f".options temp={temp} reltol=1e-4"]
    currents = []
    lo, hi = min(c["x"][0] for c in curves), max(c["x"][-1] for c in curves)
    if kind == "cv":  # One transistor for each gate voltage, and one AC point.
        grid = np.linspace(lo, hi, 37)
        for i, v in enumerate(grid):
            lines += [f"Vg{i} g{i} 0 {v:.6g} ac 1", f"N{i} 0 g{i} 0 0 t{i} m1 w={WIDTH} l={length}"]
            lines += [f"Rt{i} t{i} 0 1e9"]
            currents.append(f"imag(i(Vg{i}))")
        analysis = "ac lin 1 100k 100k"
    else:
        lines.append("Vx x 0 0")
        for i, c in enumerate(curves):
            nodes, sense = (f"d{i} x", f"Vd{i}") if kind == "transfer" else (f"d{i} g{i}", f"Vd{i}")
            if kind == "transfer":
                lines.append(f"Vd{i} d{i} 0 {c['bias']}")
            elif kind == "output":
                lines += [f"Vd{i} x d{i} 0", f"Vg{i} g{i} 0 {c['bias']}"]
            else:
                nodes, sense = f"d{i} g{i}", f"Vg{i}"
                lines += [f"Vg{i} x g{i} 0", f"Vd{i} d{i} 0 {c['bias']}"]
            lines += [f"N{i} {nodes} 0 0 t{i} m1 w={WIDTH} l={length}", f"Rt{i} t{i} 0 1e9"]
            currents.append(f"i({sense})")
        step = 0.05 if kind == "transfer" else 0.1
        analysis = f"dc Vx {np.floor(lo * 10) / 10:g} {np.ceil(hi * 10) / 10:g} {step}"
    table = folder / f"{kind}_{temp:g}.txt"
    netlist = table.with_suffix(".cir")
    netlist.write_text("\n".join([*lines, ".end", ""]))
    return table, [f"source {netlist}", analysis, f"wrdata {table} {' '.join(currents)}"]


def simulate(card, target, osdi, curves):
    """Return the simulated value at each measured point, one array per curve."""
    length = target["length"]
    # A short pulse does not heat the device.
    overrides = {"rth": 0} if target.get("pulsed") else {}
    groups = {}
    for curve in curves:
        groups.setdefault((curve["kind"], curve["temp"]), []).append(curve)
    found = {}
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        # One ngspice process runs all the netlists. The start takes longer than the sweeps.
        script = ["* fit", ".control", f"pre_osdi {osdi}", "set wr_singlescale", "set numdgt=10"]
        tables = []
        for group in groups.values():
            table, commands = deck(card, length, folder, group, overrides)
            tables.append(table)
            script += commands
        (folder / "main.cir").write_text("\n".join([*script, ".endc", ".end", ""]))
        subprocess.run(["ngspice", "-b", "main.cir"], cwd=folder, capture_output=True, timeout=30)
        for group, table in zip(groups.values(), tables, strict=True):
            rows = np.loadtxt(table, ndmin=2)
            if group[0]["kind"] == "cv":
                x = np.linspace(min(c["x"][0] for c in group), max(c["x"][-1] for c in group), 37)
                values = -rows[0, 1:] / (2 * np.pi * 1e5) / (WIDTH * length)
                for c in group:
                    found[c["id"]] = np.interp(c["x"], x, values)
                continue
            sign = -1 if group[0]["kind"] == "transfer" else 1
            if len(rows) < 3 or not np.isfinite(rows).all() or rows[-1, 0] < group[0]["x"][-1]:
                raise ValueError("the sweep did not finish")
            for i, c in enumerate(group):
                found[c["id"]] = np.interp(c["x"], rows[:, 0], sign * rows[:, i + 1] / WIDTH)
    return [found[c["id"]] for c in curves]


# ---------------------------------------------------------------- errors


def on_level(curves):
    drain = [c["y"].max() for c in curves if c["kind"] in ("transfer", "output")]
    return ON_STATE * max(drain, default=0)


def errors(curves, values):
    """Return {part: list of (curve_id, errors)}.

    The on state and C-V use the relative error. The rest uses decades.
    """
    parts = {key: [] for key in ("on", "subthreshold", "gate", "cv")}
    level = on_level(curves)
    for c, got in zip(curves, values, strict=True):
        if c["kind"] in ("transfer", "output"):
            on = c["y"] >= level
            parts["on"].append((c["id"], got[on] / c["y"][on] - 1))
            if c["kind"] == "transfer":
                low = ~on & (c["y"] > c["floor"])
                ratio = np.maximum(got[low], 1e-12) / c["y"][low]
                parts["subthreshold"].append((c["id"], np.log10(ratio)))
        elif c["kind"] == "gate":
            use = c["y"] >= c["floor"]
            ratio = np.maximum(np.abs(got[use]), 1e-12) / c["y"][use]
            parts["gate"].append((c["id"], np.log10(ratio)))
        else:
            use = c["y"] > 0.1 * c["y"].max()
            parts["cv"].append((c["id"], got[use] / c["y"][use] - 1))
    return {k: [(i, e) for i, e in v if len(e)] for k, v in parts.items()}


def rms(part):
    """The RMS over all points of all curves."""
    return float(np.sqrt(np.mean(np.concatenate([e for _, e in part]) ** 2))) if part else None


def split_curves(target, curves, part):
    """Give the two parts of an output curve the same weight.

    The part at a low drain voltage has few points, but it sets the output low of a logic gate.
    The key "linear" in targets.yaml is the drain voltage between the two parts.
    """
    if "linear" not in target:
        return part
    level, by_id, result = on_level(curves), {c["id"]: c for c in curves}, []
    for name, e in part:
        curve = by_id[name]
        low = curve["x"][curve["y"] >= level] <= target["linear"]
        if curve["kind"] == "output" and low.any() and not low.all():
            result += [(name, e[low]), (name, e[~low])]
        else:
            result.append((name, e))
    return result


def residuals(target, curves, values):
    """Each curve has the same weight, whatever its number of points."""
    parts = errors(curves, values)
    parts["on"] = split_curves(target, curves, parts["on"])
    out = []
    for key, part in parts.items():
        for _, e in part:
            out.append(WEIGHTS[key] * np.clip(e, -5, 5) / np.sqrt(len(e) * len(part)))
    pairs = np.array(list(thresholds(target, curves, values).values()))
    if len(pairs):
        shift = np.nan_to_num(pairs[:, 1] - pairs[:, 0], nan=1.0)
        out.append(WEIGHTS["threshold"] * shift / np.sqrt(len(pairs)))
    return np.concatenate(out)


def threshold(x, y, window=0.6):
    """Linear extrapolation: the steepest line through the curve meets zero current here."""
    best = 0, np.nan
    for start in x:
        use = (x >= start) & (x <= start + window)
        if use.sum() < 4 or np.ptp(x[use]) < 0.75 * window:
            continue
        slope, offset = np.polyfit(x[use], y[use], 1)
        best = max(best, (slope, -offset / slope))
    return float(best[1])


def thresholds(target, curves, values):
    """Return {curve_id: [measured, simulated]} in volts."""
    result = {}
    for group in target["threshold"]:
        # A paper can print one curve as a log part and a linear part. Join them.
        chosen = [(c, v) for c, v in zip(curves, values, strict=True) if c["id"] in group]
        if not chosen:
            continue
        x = np.concatenate([c["x"] for c, _ in chosen])
        order = np.argsort(x)
        measured_id = np.concatenate([c["y"] for c, _ in chosen])[order]
        simulated_id = np.concatenate([v for _, v in chosen])[order]
        result[group[-1]] = [threshold(x[order], y) for y in (measured_id, simulated_id)]
    return result


# ---------------------------------------------------------------- fit


def make_card(target, names, x):
    """Turn the free values into a full card, with the links between parameters."""
    card = dict(target["fixed"])
    for name, value in zip(names, x, strict=True):
        card[name] = float(value)
    card["rcd"] = card["rcs"]
    # MVSG derives the access resistance from rsh only if these mobilities agree.
    card["mu0rs"] = card["mu0rd"] = card["mu0"]
    # The MVSG source asks for this ratio of alpha to ss.
    card.setdefault("alpha", 3.5 * card["ss"] / 0.065)
    if not card["igmod"]:
        return card
    card["ijd"], card["irecd"] = card["ijs"], card["irecs"]
    for a, b in (("pg_paramd", "pg_params"), ("pgsrecd", "pgsrecs"), ("vgsatd", "vgsats"),
                 ("fracd", "fracs"), ("vgsatqd", "vgsatqs"), ("betarecd", "betarecs")):  # fmt: skip
        card[a] = card[b]
    return card


def fit(target, osdi, pool, starts, seed):
    """Fit the gate current alone first. Then fit all free parameters to all curves."""
    curves = measured(target)
    free = dict(target["free"])
    gate = [n for n in free if n in GATE]
    if gate:
        only = [c for c in curves if c["kind"] == "gate"]
        stage = target | {"free": {n: free[n] for n in gate}}
        stage["fixed"] = {n: v[0] for n, v in free.items() if n not in gate} | target["fixed"]
        card, _ = search(stage, only, osdi, pool, starts, seed)
        for n in gate:
            free[n] = [card[n], *free[n][1:]]
    card, at_limit = search(target | {"free": free}, curves, osdi, pool, starts, seed)
    return card, curves, at_limit


def search(target, curves, osdi, pool, starts, seed):
    names = list(target["free"])
    spec = np.array([target["free"][n][:3] for n in names], dtype=float)
    logs = np.array([len(target["free"][n]) > 3 for n in names])
    spec[logs] = np.log10(spec[logs])
    first, low, high = spec.T
    size = len(residuals(target, curves, [c["y"] for c in curves]))

    def values(u):
        x = low + u * (high - low)
        return np.where(logs, 10.0 ** np.where(logs, x, 0), x)

    def residual(u):
        try:
            card = make_card(target, names, values(u))
            return residuals(target, curves, simulate(card, target, osdi, curves))
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
            return np.full(size, 3 / np.sqrt(size))

    def jacobian(u):
        step = np.where(u < 0.5, 2e-3, -2e-3)
        shifted = [u + step * np.eye(len(u))[i] for i in range(len(u))]
        base, *rest = pool.map(residual, [u, *shifted])
        return np.array([(r - base) / s for r, s in zip(rest, step, strict=True)]).T

    # The first start is in targets.yaml. The other starts are random, with a fixed seed.
    random = np.random.default_rng(seed)
    u0 = (first - low) / (high - low)
    trials = [u0] + [np.clip(u0 + random.normal(0, 0.2, len(u0)), 0.03, 0.97)
                     for _ in range(8 * (starts - 1))]  # fmt: skip
    costs = [float(np.sum(r**2)) for r in pool.map(residual, trials)]
    order = [0] + [i for i in np.argsort(costs) if i != 0][: starts - 1]
    best = None
    for i in order:
        r = least_squares(residual, np.clip(trials[i], 1e-3, 1 - 1e-3), jac=jacobian,
                          bounds=(0, 1), max_nfev=60, ftol=1e-4, xtol=1e-4)  # fmt: skip
        print(f"  start {i}: cost {costs[i]:.4f} -> {2 * r.cost:.5f}", flush=True)
        if best is None or r.cost < best.cost:
            best = r
    # Round first, so that the report describes the card in the file.
    final = [float(f"{v:.4g}") for v in values(best.x)]
    at_limit = [n for n, u in zip(names, best.x, strict=True) if min(u, 1 - u) < 0.01]
    return make_card(target, names, final), at_limit


# ---------------------------------------------------------------- output


def summarize(target, card, curves, at_limit, osdi):
    values = simulate(card, target, osdi, curves)
    parts = errors(curves, values)
    result = {
        "on_rms_percent": 100 * rms(parts["on"]),
        "subthreshold_rms_decades": rms(parts["subthreshold"]),
        "gate_rms_decades": rms(parts["gate"]),
        "cv_rms_percent": 100 * rms(parts["cv"]) if parts["cv"] else None,
        "curves": {
            i: float(np.sqrt(np.mean(e**2))) for part in parts.values() for i, e in part
        },
        "threshold_V": thresholds(target, curves, values),
        "at_limit": at_limit,
        "free": {n: card[n] for n in target["free"]},
    }  # fmt: skip
    result = json.loads(json.dumps(result), parse_float=lambda s: float(f"{float(s):.4g}"))
    return result, values


# The highest drain voltage and gate voltage of each card, in V. ngspice can warn above them.
# docs/spec/process_spec.md and params/ give the reasons.
RATINGS = {"hemt_e": (15, 6), "hemt_d": (15, 6), "hemt_p": (100, 7)}


def rating_lines(name):
    """Return two resistors that carry almost no current, with a voltage limit in ngspice.

    ngspice checks the limits only with ".option warn=1". Xyce has no such check.
    """
    if name not in RATINGS:
        return []
    vds, vgs = RATINGS[name]
    return [
        "Rvds d s 1e12 vds_limit",
        "Rvgs g s 1e12 vgs_limit",
        f".model vds_limit r (bv_max={vds})",
        f".model vgs_limit r (bv_max={vgs})",
    ]


def write_card(name, target, card, folder):
    """Write the card as a subcircuit, once for ngspice and once for Xyce."""
    scaled = ("rth", "cth", "minc", "lgs", "lgd")
    size = f"l={target['length']:g} lgs={card['lgs']:g} lgd={card['lgd']:g} nf=1"
    card = card | target.get("assumed", {})
    tss = card.pop("tss", 0)
    # MVSG does not scale these three with the width.
    widths = [f"rth={{{card['rth']:g}/w}}", f"cth={{{card['cth']:g}*w}}"]
    widths += [f"minc={{{card['minc']:g}*w}}", "lgs={lgs}", "lgd={lgd}"]
    for simulator, device, module, temperature in (
        ("ngspice", "N1", "mvsg_cmc", "temper"),
        ("xyce", "Ymvsg_cmc_320 1", "mvsg_cmc_320", "temp"),
    ):
        # The swing follows the ambient temperature, not the self-heating.
        factor = f"*(1+{tss:.6g}*({temperature}-{card['tnom']:g}))"
        pairs = [
            f"ss={{{v:.6g}{factor}}}" if tss and k == "ss" else f"{k}={v:.6g}"
            for k, v in card.items()
            if k not in scaled
        ] + widths
        lines = [
            f"* {target['title']}",
            f"* For {simulator}. Made by models/fit/fit.py. Do not edit this file.",
            "* Nodes: drain, gate, source, bulk. w is the total gate width, and nf is the number",
            "* of fingers. The fit holds only for the default l, lgs, and lgd.",
            f".subckt {name} d g s b w=10u {size}",
            f"{device} d g s b dt card w={{w/nf}} l={{l}} ngf={{nf}}",
            "Rdt dt 0 1e9",
            *(rating_lines(name) if simulator == "ngspice" else []),
            f".model card {module}",
            *["+ " + " ".join(pairs[i : i + 6]) for i in range(0, len(pairs), 6)],
            ".ends",
            "",
        ]
        path = folder / simulator / f"{name}.lib"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines), encoding="utf-8")


# From cold to hot, for plots with one to six temperatures
BLUE, TEAL, GOLD, ORANGE, RED = "#1f5fa8", "#1a9988", "#c49a00", "#e07020", "#b02020"
COLORS = {
    1: [BLUE], 2: [BLUE, RED], 3: [BLUE, GOLD, RED], 4: [BLUE, TEAL, GOLD, RED],
    5: [BLUE, TEAL, GOLD, ORANGE, RED], 6: [BLUE, "#3f8fd0", TEAL, GOLD, ORANGE, RED],
}  # fmt: skip


def plot(name, target, curves, values, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kinds = [k for k in ("transfer", "output", "gate", "cv") if any(c["kind"] == k for c in curves)]
    figure, axes = plt.subplots(1, len(kinds) + 1, figsize=(4 * len(kinds) + 4, 3.8))
    panels = [("transfer", "log"), ("transfer", "linear")]
    panels += [(k, "log" if k == "gate" else "linear") for k in kinds if k != "transfer"]
    label = {"transfer": "$I_D$ (A/m)", "output": "$I_D$ (A/m)", "gate": "$|I_G|$ (A/m)",
             "cv": "$C_G$ (F/m²)"}  # fmt: skip
    temps = sorted({c["temp"] for c in curves})
    colors = dict(zip(temps, COLORS[len(temps)], strict=True))
    for ax, (kind, scale) in zip(axes, panels, strict=True):
        for c, got in zip(curves, values, strict=True):
            if c["kind"] != kind:
                continue
            color = colors[c["temp"]]
            every = max(1, len(c["x"]) // 25)
            ax.plot(c["x"][::every], c["y"][::every], "o", ms=3, mfc="none", color=color)
            ax.plot(c["x"], np.abs(got), "-", lw=1.2, color=color)
        ax.set_yscale(scale)
        ax.set_xlabel("$V_{DS}$ (V)" if kind == "output" else "$V_{GS}$ (V)")
        ax.set_ylabel(label[kind])
        ax.grid(alpha=0.3)
    handles = [plt.Line2D([], [], color=colors[t], label=f"{t:g} °C") for t in temps]
    axes[0].legend(handles=handles, loc="lower right", fontsize=8)
    figure.suptitle(f"{name}: circles = paper, lines = MVSG")
    figure.tight_layout()
    figure.savefig(path, dpi=110)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--targets", type=Path, default=HERE / "targets.yaml")
    parser.add_argument("--only", nargs="+", help="fit only these targets")
    parser.add_argument("--starts", type=int, default=2, help="number of starts for each target")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    parser.add_argument("--out", type=Path, default=HERE, help="directory for summary and plots")
    parser.add_argument("--cards", type=Path, default=HERE.parent / "cards")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    if not osdi.exists():
        parser.error(f"{osdi} does not exist. Run models/mvsg/build.sh first.")
    os.environ["OMP_NUM_THREADS"] = "1"
    targets = yaml.safe_load(args.targets.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    summary = args.out / "summary.json"
    results = json.loads(summary.read_text()) if args.only and summary.exists() else {}
    with ThreadPoolExecutor(args.jobs) as pool:
        for name in args.only or targets:
            target = targets[name]
            for other, parameters in target.get("copy", {}).items():
                if other not in results:
                    parser.error(f"{name} needs the fit of {other} first")
                for parameter in parameters:
                    target["fixed"][parameter] = results[other]["free"][parameter]
            print(name, flush=True)
            card, curves, at_limit = fit(target, osdi, pool, args.starts, seed=1)
            results[name], values = summarize(target, card, curves, at_limit, osdi)
            if target.get("card", name):
                write_card(target.get("card", name), target, card, args.cards)
            plot(name, target, curves, values, args.out / f"{name}.png")
            print(json.dumps(results[name], indent=1), flush=True)
    summary.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
