#!/usr/bin/env python3
"""Simulate the boost converter in the steady state, and check it against its limits.

A converter needs hundreds of periods to settle, because its output capacitor and its inductor
store energy. The script does not wait for this. It starts close to the steady state, measures how
much the two stored values change in one period, and corrects them. After the last run, the
remaining distance to the steady state is in the results.

Without --only, the script runs all corners and writes results.csv. Run it in the tool container,
after models/mvsg/build.sh.
"""

import argparse
import csv
import itertools
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import astuple, dataclass, fields
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CARDS = REPO / "models" / "cards"
WIRES = (
    HERE / "control_wires.cir",
    REPO / "libs" / "power" / "gate_driver_wires.cir",
    REPO / "libs" / "power" / "hemt_p_wires.cir",
)

VIN, VDD, VDR = 24.0, 5.0, 6.5  # V: the input, the logic supply, and the driver supply
PERIOD = 1000.0  # ns, two periods of the clock
LOAD = 2700.0  # ohm
# The parts beside the chip. README.md gives their sources.
INDUCTOR, WINDING, INDUCTOR_C = 680e-6, 2.2, 4.75e-12  # H, ohm, F
CAPACITOR, CAPACITOR_R = 100e-9, 0.01  # F, ohm
DIODE = ".model schottky d is=0.183u n=1.53 rs=1.76 cjo=10p vj=0.56 m=0.5"
PIN, LOOP = 1.0, 5.0  # nH: each pin of the chip, and the loop through the diode and the capacitor

FIRST = 100.0  # ns, when the switch turns on for the first time
START = FIRST + PERIOD - 10  # ns, start of the period that we measure
STOP = START + PERIOD + 10

# {result: (lowest, highest)}
LIMITS = {
    "vout_V": (44.0, 50.0),
    "duty": (0.48, 0.52),
    "coil_peak_mA": (None, 50.0),  # At turn-off. The gate driver is checked up to this current
    "drain_max_V": (None, 80.0),  # The transistor breaks down at 100 V
    "drain_on_V": (None, 1.5),
    "gate_max_V": (None, 7.0),
    "gate_min_V": (-4.0, None),
    "gate_off_V": (None, 2.5),  # Highest gate voltage after the turn-off
    "balance_%": (-0.5, 0.5),  # Input power that is missing in the sum of the output and the losses
    "distance_V": (-0.05, 0.05),  # From the steady state, for the output voltage
    "distance_mA": (-0.05, 0.05),  # and for the inductor current
}


@dataclass(frozen=True)
class Case:
    """One set of conditions. The off-chip parts always stay at 25 °C."""

    corner: str = "tt"
    temp_C: int = 25  # of the chip
    supply: float = 1.0  # Factor of the 5 V and the 6.5 V supply
    vth_shift_V: float = 0.0  # Shift of the threshold voltage of the power transistor
    vin: float = 1.0  # Factor of the input voltage
    inductor: float = 1.0  # Factor of the inductance


def all_cases():
    """Return the typical case, the 60 extreme cases of the gate driver, and three with the highest
    inductor current."""
    cases = [Case()]
    cases += [
        Case(corner, temp, supply, shift)
        for corner, temp, supply, shift in itertools.product(
            ("tt", "ff", "ss", "fs", "sf"), (-40, 25, 150), (0.95, 1.05), (-0.28, 0.48)
        )
    ]
    cases += [
        Case("tt", 25, 1.0, 0.0, 1.05, 0.8),
        Case("ff", -40, 1.05, -0.28, 1.05, 0.8),
        Case("ss", 150, 0.95, 0.57, 1.05, 0.8),
    ]
    return cases


def chip(case, clock=None, stop="0", control=None):
    """Return the lines of the chip with its supplies. ngspice reads the name gnd as node 0, so the
    ground is vss. control can hold the netlist of another control logic, as in Lab E."""
    high = VDD * case.supply
    clock = clock or f"PULSE(0 {high:g} {FIRST}n 2n 2n {PERIOD / 4 - 2}n {PERIOD / 2}n)"
    return [
        f".lib {CARDS}/NAME/corners.lib {case.corner}",
        f".include {CARDS}/NAME/hemt_p.lib",
        f".include {WIRES[2]}",
        control or f".include {WIRES[0]}",
        f".include {WIRES[1]}",
        f"Vvdd vdd0 0 {high:g}",
        f"Vvdr vdr0 0 {VDR * case.supply:g}",
        f"Lvdd vdd0 vdd {PIN}n",
        f"Lvdr vdr0 vdr {PIN}n",
        f"Lvss vss 0 {PIN}n",
        f"Vclk clk 0 {clock}",
        f"Vstop stop 0 {stop}",
        "Xcontrol clk stop pwm vdd vss 0 control",
        "Xdriver pwm gate vdd vdr vss 0 gate_driver",
        f"Vshift gate shifted {case.vth_shift_V:g}",
        "Xpower d shifted vss 0 hemt_p_wires",
        "Vdrain drain d 0",
        f"Ldrain switch drain {PIN}n",
    ]


def power_path(case, load=LOAD, vin=None):
    """Return the lines of the input, the inductor, the rectifier, and the output."""
    return [
        f"Vin vin 0 {vin or f'{VIN * case.vin:g}'}",
        "Vcoil vin coil 0",
        f"Rcoil coil coil2 {WINDING}",
        f"Lcoil coil2 switch {INDUCTOR * case.inductor:g}",
        f"Ccoil coil2 switch {INDUCTOR_C:g}",
        DIODE,
        "Drect switch cathode schottky temp=25",
        "Vrect cathode loop 0",
        f"Lloop loop vout {LOOP}n",
        f"Cout vout esr {CAPACITOR:g}",
        f"Resr esr 0 {CAPACITOR_R}",
        f"Rload vout 0 {load:g}",
    ]


def start_from(current, voltage, case, state=None):
    """Return the lines that start the converter at this inductor current and output voltage.

    A current source beside the inductor that steps up is the same as an initial current. The
    flip-flop starts with q high, so that the first clock edge turns the switch on. Another
    control logic needs its own state, a line with ".ic".
    """
    high = VDD * case.supply
    at = FIRST + PERIOD / 20
    return [
        f"Istart coil2 switch PWL(0 0 {at}n 0 {at + 1}n {current:g})",
        f".ic V(vout)={voltage:g}",
        state or f".ic V(Xcontrol.q)={high:g} V(Xcontrol.q2)=0 V(Xcontrol.m2)={high:g}",
    ]


NAMES = ("pwm", "gate", "vss", "drain", "switch", "cathode", "vout", "i_coil", "i_drain", "i_rect",
         "i_vdd", "i_vdr")  # fmt: skip
OUTPUTS = (
    "V(pwm) V(gate) V(vss) V(drain) V(switch) V(cathode) V(vout) I(Vcoil) I(Vdrain) I(Vrect) "
    "I(Vvdd) I(Vvdr)"
)


def run(simulator, build, lines, temp, stop=STOP, names=NAMES, outputs=OUTPUTS, step=5.0,
        timeout=300):  # fmt: skip
    """Simulate, and return {name: values}. The time is in ns."""
    build = build.resolve()
    # MVSG sometimes stops ngspice at an edge. Other settings then help.
    for reltol, scale in ((3e-4, 1), (2e-4, 0.5), (1e-4, 1), (1e-3, 0.1), (3e-4, 0.05)):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder, "out.txt")
            tran = f"tran 0.1n {stop}n 0 {step * scale}n"
            deck = ["* boost converter", *(line.replace("NAME", simulator) for line in lines)]
            if simulator == "ngspice":
                deck += [f".options temp={temp} method=gear reltol={reltol} abstol=1e-9"]
                deck += [".options vntol=1e-5 chgtol=1e-15 gmin=1e-11", ".control"]
                deck += ["set wr_singlescale", f"pre_osdi {build / 'mvsg.osdi'}", tran]
                deck += [f"wrdata {table} {outputs}", ".endc"]
                command = ["ngspice", "-b", "deck.cir"]
            else:
                deck = [line.replace("Xcontrol.", "Xcontrol:") for line in deck]
                deck += [f".options device temp={temp}", f".{tran}"]
                deck += [f".options timeint method=gear reltol={reltol}"]
                deck += [".options nonlin maxstep=200 searchmethod=2"]
                deck += [f".print tran format=noindex file={table} {outputs}"]
                command = ["Xyce", "-plugin", str(build / "mvsg.so"), "deck.cir"]
            Path(folder, "deck.cir").write_text("\n".join([*deck, ".end", ""]), encoding="utf-8")
            try:
                log = subprocess.run(
                    command, cwd=folder, capture_output=True, text=True, timeout=timeout
                )
            except subprocess.TimeoutExpired:
                continue
            text = table.read_text(encoding="utf-8") if table.exists() else ""
        rows = [row.split() for row in text.splitlines()]
        rows = np.array([[float(x) for x in r] for r in rows if r and r[0][0] in "-0123456789"])
        if len(rows) and np.isfinite(rows).all() and rows[-1, 0] > 0.999e-9 * stop:
            rows[:, 0] *= 1e9
            return dict(zip(("time", *names), rows.T, strict=True))
    raise RuntimeError(f"{simulator} did not finish:\n{log.stdout[-1500:]}{log.stderr[-1500:]}")


def averaged(case):
    """Return (matrix, steady state) of the averaged converter, for the state (current, voltage).

    Over many periods, the converter acts like an inductor and a capacitor with a transformer
    between them. It only has to be roughly correct, because it only makes the search faster.
    """
    off = 0.5
    resistance = WINDING + 0.5 * 5.0 + 0.5 * 3.0  # Winding, switch, and rectifier
    inductor = INDUCTOR * case.inductor
    matrix = np.array(
        [[-resistance / inductor, -off / inductor], [off / CAPACITOR, -1 / (LOAD * CAPACITOR)]]
    )
    source = np.array([(VIN * case.vin - off * 0.45) / inductor, 0.0])
    return matrix, np.linalg.solve(matrix, -source)


def steady_state(simulator, build, case, control=None, state=None):
    """Return the waves of one period in the steady state, and the distance that is left."""
    matrix, (current, voltage) = averaged(case)
    # After one period, a deviation x becomes A x. So the deviation is the change / (A - 1).
    values, vectors = np.linalg.eig(matrix)
    after = (vectors * np.exp(values * PERIOD * 1e-9) @ np.linalg.inv(vectors)).real
    # The state of the averaged converter is the mean current. The switch starts at the lowest one.
    current -= VIN * case.vin * 0.25 * PERIOD * 1e-9 / (INDUCTOR * case.inductor)
    for _ in range(5):
        lines = [*chip(case, control=control), *power_path(case)]
        lines += start_from(current, voltage, case, state)
        waves = run(simulator, build, lines, case.temp_C)
        at = [
            np.array([np.interp(t, waves["time"], waves[k]) for k in ("i_coil", "vout")])
            for t in (START, START + PERIOD)
        ]
        distance = np.linalg.solve(after - np.eye(2), at[1] - at[0])
        if abs(distance[0]) < 5e-5 and abs(distance[1]) < 0.05:
            break
        current, voltage = current - distance[0], voltage - distance[1]
    return waves, distance


def measure(waves, distance, case):
    """Return the results of one period as {name: value}. The powers are in mW."""
    time = waves["time"]
    inside = (time >= START) & (time <= START + PERIOD)
    time = time[inside]
    w = {name: values[inside] for name, values in waves.items()}

    def mean(values, part=None):
        values = values if part is None else np.where(part, values, 0.0)
        return float(np.trapezoid(values, time) / (time[-1] - time[0]))

    gate, drain = w["gate"] - w["vss"], w["drain"] - w["vss"]
    on = drain < w["vout"].mean() / 2
    settled = on & (time > START + 60) & (time < START + PERIOD / 2)
    loss = drain * w["i_drain"]
    power = {
        "in_mW": VIN * case.vin * mean(w["i_coil"]),
        "out_mW": mean(w["vout"] ** 2) / LOAD,
        "conduction_mW": mean(loss, settled),
        "switching_mW": mean(loss, ~settled),
        "rectifier_mW": mean((w["switch"] - w["cathode"]) * w["i_rect"]),
        "winding_mW": WINDING * mean(w["i_coil"] ** 2),
        # A supply gives current, so SPICE counts it as negative.
        "logic_5V_mW": -VDD * case.supply * mean(w["i_vdd"]),
        "driver_6V5_mW": -VDR * case.supply * mean(w["i_vdr"]),
    }
    power = {name: 1e3 * value for name, value in power.items()}
    losses = sum(
        power[f"{name}_mW"] for name in ("conduction", "switching", "rectifier", "winding")
    )
    control = power["logic_5V_mW"] + power["driver_6V5_mW"]
    return {
        "vout_V": mean(w["vout"]),
        "ripple_mV": 1e3 * np.ptp(w["vout"]),
        "duty": mean(np.ones_like(time), on),
        "coil_mean_mA": 1e3 * mean(w["i_coil"]),
        # At turn-off. At turn-on, a short spike charges the capacitances, see drain_spike_mA.
        "coil_peak_mA": 1e3 * float(np.interp(START + PERIOD / 2, time, w["i_coil"])),
        "drain_spike_mA": 1e3 * w["i_drain"].max(),
        "drain_max_V": drain.max(),
        "drain_on_V": float(np.interp(START + PERIOD / 2, time, drain)),
        "gate_max_V": gate.max(),
        "gate_min_V": gate.min(),
        "gate_off_V": gate_after_turn_off(time, gate),
        **power,
        "efficiency_%": 100 * power["out_mW"] / (power["in_mW"] + control),
        "power_path_%": 100 * power["out_mW"] / power["in_mW"],
        "balance_%": 100 * (1 - (power["out_mW"] + losses) / power["in_mW"]),
        "distance_V": distance[1],
        "distance_mA": 1e3 * distance[0],
    }


def gate_after_turn_off(time, gate):
    """Return the highest gate voltage from 2 ns after the gate has fallen below 1 V.

    The rising drain voltage pushes a current into the gate. If this lifts the gate too far, the
    switch turns on again.
    """
    low = np.nonzero((time > START + PERIOD / 2) & (gate < 1.0))[0]
    return float(gate[time > time[low[0]] + 2].max()) if len(low) else np.inf


def problems(found):
    """Return the names of the results outside their limits."""
    return [
        name
        for name, (low, high) in LIMITS.items()
        if (low is not None and found[name] < low) or (high is not None and found[name] > high)
    ]


def check(simulator, build, case):
    """Simulate one case, and return the results."""
    waves, distance = steady_state(simulator, build, case)
    return measure(waves, distance, case)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi and mvsg.so")
    parser.add_argument("--only", choices=("typical",), help="run one case, and write no file")
    parser.add_argument("--simulator", choices=("ngspice", "xyce"), default="ngspice")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parallel simulations")
    args = parser.parse_args()
    os.environ["OMP_NUM_THREADS"] = "1"
    cases = [Case()] if args.only else all_cases()
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda case: check(args.simulator, args.build, case), cases))

    failures = 0
    for case, found in zip(cases, results, strict=True):
        wrong = problems(found)
        failures += bool(wrong)
        if wrong:
            print(f"FAIL  {case}: {', '.join(f'{n} = {found[n]:.3f}' for n in wrong)}")
    if args.only:
        for name, value in results[0].items():
            print(f"{name:16} {value:8.2f}")
    else:
        for name in results[0]:
            values = [found[name] for found in results]
            print(f"{name:16} {values[0]:8.2f}   {min(values):8.2f} to {max(values):8.2f}")
        if args.simulator == "ngspice":
            with open(HERE / "results.csv", "w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file, lineterminator="\n")
                writer.writerow([*(field.name for field in fields(Case)), *results[0]])
                for case, found in zip(cases, results, strict=True):
                    writer.writerow([*astuple(case), *(f"{v:.3f}" for v in found.values())])
    print(f"{len(cases) - failures} of {len(cases)} cases are inside the limits")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
