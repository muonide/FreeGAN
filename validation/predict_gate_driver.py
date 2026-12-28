#!/usr/bin/env python3
"""Predict the switching of the two measured circuits of test F, before anybody opens the results.

chip: the GaN driver chip of you2019mvsg (Fig. 9). Its schematic and its parasitic components are
also in yamashita2018driver (Figs. 14 and 15, Tables I, III, and V).
board: the packaged 150 mm transistor with a commercial driver of yamashita2018driver (Fig. 11).

The papers do not state the gate supply, so the script predicts every value for a range of supplies.
gate_driver.md has all assumptions. The script writes gate_driver/predicted.csv. With --chip-supply
it writes predicted_at_supply.csv, and with --after-look it writes after_look.csv. Run it in the
tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CARDS = HERE / "gate_driver" / "card_test_f"  # hemt_p as it was in test F
PRINTED = "package 0.9 nF"
FRINGE = ("cofsm0", "cofdsm0", "cofdsm", "cofdm0", "cofdm")

# ns. The chip switches at 10 MHz. The board has longer pulses, so that its gate voltage settles.
PERIOD = {"chip": 100.0, "board": 400.0}
FIRST = 20.0  # ns, the start of the first pulse. The script measures the second one.
SUPPLIES = np.arange(5, 8.01, 0.5)  # V
SHIFTS = (0.0, -0.28, 0.48)  # V, of the threshold voltage
BUS = {"chip": 100.0, "board": 50.0}  # V
RESULTS = ("VGS_high_V", "VGS_peak_V", "tr_GS_ns", "tf_GS_ns", "ton_ns", "toff_ns")


@dataclass(frozen=True)
class Case:
    """One simulation."""

    circuit: str  # chip or board
    supply: float
    shift: float = 0.0
    note: str = ""  # What differs from the main prediction
    tested: bool = False  # The board has the card of the transistor that was tested
    amplitude: float = 0.0  # V, of the input signals of the chip. 0 means the supply.
    edge: float = 3.0  # ns, of the input signals of the chip, from 0 % to 100 %
    fringe: bool = False  # The driver transistors have the field-plate capacitances of hemt_p
    cds: str = "0.9p"  # Of the package. The paper prints 0.9 nF, see gate_driver.md
    pull_up: float = 2.2  # ohm, of the commercial driver
    slow: float = 1.0  # Factor of the output edges of the commercial driver


def card(simulator, name, case, fringe=True):
    """Return hemt_p with another name and threshold voltage."""
    text = (CARDS / simulator / "hemt_p.lib").read_text(encoding="utf-8")
    values = {"vto": 3.452}
    if case.tested:
        fit = json.loads((HERE / "gate_driver" / "tested_transistor.json").read_text())
        values = {key: fit[key] for key in ("vto", "vx0", "mu0")}
        values |= {"mu0rs": fit["mu0"], "mu0rd": fit["mu0"]}
    values["vto"] += case.shift
    if not fringe:
        values |= dict.fromkeys(FRINGE, 0)
    for key, value in values.items():
        text, count = re.subn(rf"\b{key}=[-+.\de]+", f"{key}={value:.6g}", text)
        if count != 1:
            raise ValueError(f"{key} is {count} times in the card")
    return text.replace("hemt_p", name).replace(" card", f" card_{name}")


def branch(name, a, b, inductance, resistance):
    """Return an inductor in nH and a resistor in mohm, in series from a to b."""
    return [f"L{name} {a} {name}_x {inductance}n", f"R{name} {name}_x {b} {resistance}m"]


def package(drain, gate, source, cds):
    """Return the capacitances between the pins of the package (Table III)."""
    lines = []
    for name, a, b, c, r in (
        ("gs", gate, source, "0.4p", 70),
        ("gd", gate, drain, "0.8p", 0.72),
        ("ds", drain, source, cds, 3.3),
    ):
        lines += [f"Cpkg{name} {a} pkg{name} {c}", f"Rpkg{name} pkg{name} {b} {r}"]
    return lines


def leads(gate, cds):
    """Return the leads from the pins (dp, gp, 0) to the chip (d, gate, s), as in Table III."""
    return [
        *branch("pkg_d", "dp", "d", 2.4, 0.4),
        *branch("pkg_g", "gp", gate, 5, 30),
        *branch("pkg_s", "s", "0", 4, 0.5),
        *package("dp", "gp", "0", cds),
    ]


def signal(period, before, high, edge):
    """Return two pulses from 0 V to high, or from high to 0 V if before is true."""
    first, second = (high, 0) if before else (0, high)
    points = [f"0n {first:g}"]
    for start in (FIRST, FIRST + period):
        for time, old, new in ((start, first, second), (start + period / 2, second, first)):
            points += [f"{time:g}n {old:g}", f"{time + edge:g}n {new:g}"]
    return f"PWL({' '.join(points)})"


def chip(simulator, case):
    """Return the driver chip with its parasitic components."""
    period = PERIOD["chip"]
    parts = [
        ("p1", "vdd", "a1", 0.075, 30.0),
        ("p2", "sl", "gfl", 0.143, 70.4),
        ("p3", "sh", "gfh", 0.134, 80.0),
        ("p4", "vdd2", "a4", 0.092, 35.0),
        ("p5", "b4", "dfh", 0.004, 2.5),
        ("p6", "dfh", "gsh", 0.037, 25.6),
        ("p7", "sfh", "out", 0.028, 18.7),
        ("p8", "b8", "dfl", 0.033, 24.0),
        ("p9", "dfl", "gsl", 0.047, 26.7),
        ("p10", "sfl", "ssl", 0.021, 7.1),
        ("p11", "ssl", "s", 0.056, 8.0),
        ("p12", "a1", "dsh", 0.274, 80.0),
        ("p13", "ssh", "out", 0.079, 16.0),
        ("p14", "out", "dsl", 0.064, 20.0),
        ("p15", "out", "g", 0.060, 17.1),
    ]
    size = "l=1.3u lgs=0.75u lgd=1.5u"
    return [
        card(simulator, "hemt_p", case),
        card(simulator, "hemt_driver", case, fringe=case.fringe),
        *(line for part in parts for line in branch(*part)),
        "Rh a4 b4 14.1",
        "Rl a1 b8 14.1",
        f"Xfh dfh gfh sfh 0 hemt_driver w=8m nf=160 {size}",
        f"Xfl dfl gfl sfl 0 hemt_driver w=8m nf=160 {size}",
        f"Xsh dsh gsh ssh 0 hemt_driver w=24m nf=480 {size}",
        f"Xsl dsl gsl ssl 0 hemt_driver w=24m nf=480 {size}",
        "Xpower d out s 0 hemt_p w=70m nf=1400 lgd=4u",
        *leads("g", case.cds),
        f"Vdd vdd 0 {case.supply:g}",
        ".model schottky d is=2e-6 n=1.05 rs=0.1 cjo=30p",
        "Dbs vdd vdd2 schottky",
        "Cbs vdd2 gp 50n",
        # The power transistor is on while the low-side input is high and the high-side one is low.
        f"Vsl sl 0 {signal(period, False, case.amplitude or case.supply, case.edge)}",
        f"Vsh sh gp {signal(period, True, case.amplitude or case.supply, case.edge)}",
        "Rload bus r1 25",
        "Lload r1 dp 9n",  # 4 nH of the load, and 5 nH of the wire
    ]


def board(simulator, case):
    """Return the packaged transistor with a model of the MAX5048 driver."""
    period = PERIOD["board"]
    # Output edges with 1 nF: 12 ns at 4.5 V, 8 ns at 10 V, and about 3 ns down. Without the output
    # resistance, 10.9, 6.7, and 2.9 ns remain from 10 % to 90 %.
    rise = case.slow * np.interp(case.supply, (4.5, 10), (10.9, 6.7)) / 0.8
    fall = case.slow * 2.9 / 0.8
    # The tested transistor has a series resistance in addition to its card.
    fit = json.loads((HERE / "gate_driver" / "tested_transistor.json").read_text())
    switch = "sw vt=0.5 vh=0.2" if simulator == "ngspice" else "vswitch von=0.7 voff=0.3"
    series = fit["series"] if case.tested else 1e-6
    return [
        card(simulator, "hemt_p", case),
        f"Vup up vss {signal(period, False, case.supply, rise)}",
        f"Vdown down vss {signal(period, False, case.supply, fall)}",
        # Only one output conducts at a time.
        f"Vselect select 0 {signal(period, False, 1, 0.1)}",
        "Vone one 0 1",
        f".model pull_up {switch} ron={case.pull_up:g} roff=1e6",
        f".model pull_down {switch} ron=0.3 roff=1e6",
        "Sup up p1 select 0 pull_up",
        "Sdown down n1 one select pull_down",
        "Lp p1 p2 3n",
        "Rgp p2 line 10",
        "Ln n1 n2 3n",
        "Rgn n2 line 10",
        "Lline line gp 4n",
        "Lvss vss 0 3n",
        *leads("g", case.cds),
        f"Rseries d d1 {series}",
        "Xpower d1 g s 0 hemt_p w=150m nf=3000 lgd=6u",
        "Rload bus r1 10.5",
        "Lload r1 dp 9n",
    ]


def run(simulator, build, case, tolerances=(3e-4, 2e-4, 1e-3, 1e-4, 5e-4, 2e-3)):
    """Simulate, and return the time in ns, the gate voltage, and the drain voltage."""
    lines = {"chip": chip, "board": board}[case.circuit](simulator, case)
    # The test points of the chip are inside the package. Those of the board are at its pins.
    outputs = "V(g) V(d) V(s)" if case.circuit == "chip" else "V(gp) V(dp)"
    build = build.resolve()
    stop = FIRST + 2 * PERIOD[case.circuit]
    log = ""
    for step, reltol in zip((0.1, 0.06, 0.05, 0.15, 0.08, 0.1), tolerances, strict=False):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder, "out.txt")
            tran = f"tran 0.05n {stop}n 0 {step}n"
            deck = ["* test F", *lines, f"Vbus bus 0 {BUS[case.circuit]}"]
            if simulator == "ngspice":
                deck += [f".options temp=25 method=gear reltol={reltol} abstol=1e-8"]
                deck += [".options vntol=1e-5 chgtol=1e-14 gmin=1e-10", ".control"]
                deck += ["set wr_singlescale", f"pre_osdi {build / 'mvsg.osdi'}", tran]
                deck += [f"wrdata {table} {outputs}", ".endc"]
                command = ["ngspice", "-b", "deck.cir"]
            else:
                deck += [".options device temp=25", f".{tran}"]
                deck += [f".options timeint method=gear reltol={reltol}"]
                deck += [".options nonlin maxstep=200 searchmethod=2"]
                deck += [f".print tran format=noindex file={table} {outputs}"]
                command = ["Xyce", "-plugin", str(build / "mvsg.so"), "deck.cir"]
            Path(folder, "deck.cir").write_text("\n".join([*deck, ".end", ""]), encoding="utf-8")
            try:
                done = subprocess.run(
                    command, cwd=folder, capture_output=True, text=True, timeout=900
                )
            except subprocess.TimeoutExpired:
                continue
            log = done.stdout[-1500:] + done.stderr[-1500:]
            text = table.read_text(encoding="utf-8") if table.exists() else ""
        rows = [row.split() for row in text.splitlines()]
        rows = np.array([[float(x) for x in r] for r in rows if r and r[0][0] in "-0123456789"])
        if len(rows) and np.isfinite(rows).all() and rows[-1, 0] > 0.999e-9 * stop:
            time, gate, drain, *source = rows.T
            source = source[0] if source else 0
            return time * 1e9, gate - source, drain - source
    raise RuntimeError(f"{simulator} did not finish {case}:\n{log}")


def crossing(time, voltage, level, start, stop):
    """Return the first time between start and stop at which the voltage crosses the level."""
    above = voltage > level
    index = np.nonzero((above[1:] != above[:-1]) & (time[1:] > start) & (time[1:] < stop))[0]
    if not len(index):
        return np.nan
    i = index[0]
    part = (level - voltage[i]) / (voltage[i + 1] - voltage[i])
    return time[i] + part * (time[i + 1] - time[i])


def measure(wave, circuit):
    """Return the results with the definitions of yamashita2018driver, Fig. 13."""
    time, gate, drain = wave
    bus, period = BUS[circuit], PERIOD[circuit]
    start = FIRST + period
    half, end = start + period / 2, start + period
    high = float(np.interp(half - 1, time, gate))

    def on(voltage, level):
        return crossing(time, voltage, level, start, half)

    def off(voltage, level):
        return crossing(time, voltage, level, half, end)

    pulse = time > start
    values = (
        high,
        gate[pulse].max(),
        on(gate, 0.9 * high) - on(gate, 0.1 * high),
        off(gate, 0.1 * high) - off(gate, 0.9 * high),
        on(drain, 0.1 * bus) - on(gate, 0.1 * high),
        off(drain, 0.9 * bus) - off(gate, 0.9 * high),
    )
    return dict(zip(RESULTS, map(float, values), strict=True))


def all_cases():
    """Return the main predictions, then the cases that show the effect of the assumptions."""
    cases = [Case(c, v, s) for c in ("chip", "board") for s in SHIFTS for v in SUPPLIES]
    cases += [Case("board", v, note="card of the tested transistor", tested=True) for v in SUPPLIES]
    printed = [replace(case, cds="0.9n") for case in cases if case.shift == 0]
    cases += [replace(case, note=(case.note + " " + PRINTED).strip()) for case in printed]
    base = Case("chip", 6)
    cases += [
        replace(base, note="input amplitude 5 V", amplitude=5),
        replace(base, note="input edges 1 ns", edge=1),
        replace(base, note="input edges 6 ns", edge=6),
        replace(base, note="driver transistors with field plates", fringe=True),
    ]
    base = Case("board", 6)
    cases += [
        replace(base, note="driver edges 30 % faster", slow=0.7),
        replace(base, note="driver edges 30 % slower", slow=1.3),
        replace(base, note="driver pull-up 4 ohm", pull_up=4),
    ]
    return cases


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi and mvsg.so")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--check", action="store_true", help="only compare two ways to simulate")
    parser.add_argument("--chip-supply", type=float, help="only predict the chip at this supply")
    parser.add_argument("--after-look", action="store_true", help="explain the errors of the board")
    args = parser.parse_args()

    if args.check:
        # ngspice stops at the edges of the chip, so Xyce runs it again with a smaller tolerance.
        for circuit, simulator, tolerance in (
            ("chip", "xyce", 3e-4),
            ("chip", "xyce", 1e-4),
            ("board", "ngspice", 3e-4),
            ("board", "xyce", 3e-4),
        ):
            wave = run(simulator, args.build, Case(circuit, 6), (tolerance,))
            found = measure(wave, circuit)
            values = "  ".join(f"{name} {value:.2f}" for name, value in found.items())
            print(f"{circuit:6}{simulator:8}{tolerance:g}  {values}", flush=True)
        return

    def predict(case):
        simulator = "xyce" if case.circuit == "chip" else "ngspice"
        found = measure(run(simulator, args.build, case), case.circuit)
        print(case, {name: round(value, 2) for name, value in found.items()}, flush=True)
        return found

    name, cases = "predicted.csv", all_cases()
    if args.chip_supply:
        name = "predicted_at_supply.csv"
        cases = [Case("chip", args.chip_supply, shift) for shift in SHIFTS]
        cases.append(replace(cases[0], note=PRINTED, cds="0.9n"))
    if args.after_look:
        # Not a prediction. The driver has fast output edges, about 1 ns.
        name, cases = "after_look.csv", []
        for cds, tested in (("0.9p", False), ("0.9n", False), ("0.9n", True)):
            note = "package 0.9 " + ("nF" if cds == "0.9n" else "pF") + ", fast driver"
            note += ", card of the tested transistor" * tested
            cases.append(Case("board", 5.78, note=note, tested=tested, cds=cds, slow=0.1))
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(predict, cases))
    with open(HERE / "gate_driver" / name, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["circuit", "supply_V", "threshold_shift_V", "note", *RESULTS])
        for case, found in zip(cases, results, strict=True):
            row = [case.circuit, f"{case.supply:g}", f"{case.shift:g}", case.note]
            writer.writerow(row + [f"{value:.2f}" for value in found.values()])


if __name__ == "__main__":
    main()
