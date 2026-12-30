#!/usr/bin/env python3
"""Simulate the standard cells, and write their noise margins and Liberty files.

The script uses the netlists with wires in freegan_stdcell_wires.cir. It writes to this directory:

- noise_margins.csv: levels, noise margins, and supply current of each gate, in all corners
- freegan_stdcell_<corner>.lib: delay, setup, hold, and power for a digital design flow

Run it in the tool container, after models/mvsg/build.sh.
"""

import argparse
import csv
import itertools
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "validation")]
from cells import CELLS  # noqa: E402
from run_inverters import measure  # noqa: E402

VDD = 5.0
HALF = VDD / 2
# The output low can reach 1 V in the worst corner, so the usual 20 % is too low.
LOW, HIGH = 0.3 * VDD, 0.7 * VDD
CORNERS = ("tt", "ff", "ss", "fs", "sf")
TEMPERATURES = (-40, 25, 150)
SLEWS = (0.1, 0.4, 1.6, 4.0)  # ns, from 30 % to 70 %
LOADS = (0.02, 0.1, 0.3, 0.9)  # pF. One input of a gate has about 0.1 pF.
LIBRARIES = {"tt_25C": ("tt", 25), "ss_150C": ("ss", 150), "ff_m40C": ("ff", -40)}
# With these other inputs, one input alone controls the output of the gate.
SIDE = {"inv": 0, "buf": 0, "nor": 0, "nan": 5}


def model_cards(corner):
    text = (REPO / "models/cards/ngspice/corners.lib").read_text(encoding="utf-8")
    return re.search(rf"^\.lib {corner}\n(.*?)^\.endl", text, flags=re.MULTILINE | re.DOTALL)[1]


class NoEdgeError(RuntimeError):
    """The output of a cell does not switch."""


class Bench:
    """Run ngspice on one cell, at one corner and temperature."""

    def __init__(self, osdi, circuit, corner, temp):
        self.osdi, self.circuit, self.temp = osdi, circuit, temp
        self.cards = model_cards(corner)
        # Slow transistors need more time for a complete edge.
        self.stretch = 3 if corner in ("ss", "fs") or temp > 100 else 1

    def call(self, name, nets):
        """Return the line that places the cell. Nets without an entry get a private name."""
        pins = re.search(rf"^\.SUBCKT {name} (.*)$", self.circuit, flags=re.MULTILINE)[1].split()
        nets = {"SUB": "0", "gnd": "0", "vdd": "vdd", **nets}
        return f"X{name} {' '.join(nets.get(pin, f'x_{pin}') for pin in pins)} {name}"

    def run(self, lines, analysis, outputs, timeout=100):
        """Return the output table. Try again with other time steps if ngspice stops early."""
        words = analysis.split()
        end = float(words[2].rstrip("n")) * 1e-9 if words[0] == "tran" else None
        for reltol, factor in ((1e-4, 1.0), (3e-4, 0.6), (3e-5, 0.8), (1e-3, 0.3)):
            if end:
                step = float(words[4].rstrip("p")) * factor
                analysis = " ".join([*words[:4], f"{step:g}p"])
            rows = self.once([*lines, f".options reltol={reltol}"], analysis, outputs, timeout)
            if not end or rows[-1, 0] > 0.999 * end:
                return rows
        raise RuntimeError(f"ngspice stopped at {rows[-1, 0] * 1e9:.1f} ns, before the end")

    def once(self, lines, analysis, outputs, timeout):
        with tempfile.TemporaryDirectory() as folder:
            deck = ["* standard cell", self.cards, self.circuit, *lines, f"Vdd vdd 0 {VDD}"]
            deck += [f".options temp={self.temp} method=gear", ".control"]
            deck += [f"pre_osdi {self.osdi}", "set wr_singlescale", "set numdgt=10", analysis]
            deck += [f"wrdata out.txt {outputs}", ".endc", ".end", ""]
            Path(folder, "deck.cir").write_text("\n".join(deck), encoding="utf-8")
            run = subprocess.run(
                ["ngspice", "-b", "deck.cir"],
                cwd=folder, capture_output=True, text=True, timeout=timeout,
            )  # fmt: skip
            out = Path(folder, "out.txt")
            if not out.exists():
                raise RuntimeError(run.stdout[-2000:] + run.stderr[-2000:])
            return np.loadtxt(out)


def edges(points, slew):
    """Return a PWL text for [(time of the middle of an edge in ns, new level in V)]."""
    ramp = slew / 0.4  # from 0 % to 100 %
    level = 0.0
    text = ["0 0"]
    for time, new in points:
        text += [f"{time - ramp / 2:.5f}n {level}", f"{time + ramp / 2:.5f}n {new}"]
        level = new
    return f"PWL({' '.join(text)})"


def cross(t, v, level, start, rising):
    """Return the first time after start where v crosses the level, or None."""
    i = np.flatnonzero((v[:-1] < level) != (v[1:] < level))
    for k in i[(t[i + 1] > start)]:
        if (v[k + 1] > v[k]) == rising:
            return t[k] + (level - v[k]) * (t[k + 1] - t[k]) / (v[k + 1] - v[k])
    return None


def edge(t, v, start, rising):
    """Return (time at 50 %, time from 30 % to 70 %) of one output edge."""
    first, last = (LOW, HIGH) if rising else (HIGH, LOW)
    a, b, middle = (cross(t, v, level, start, rising) for level in (first, last, HALF))
    if None in (a, b, middle):
        raise NoEdgeError("the output does not switch")
    return middle, b - a


def edge_charge(t, current, time, slew):
    """Return the capacitance of an input in pF, from the charge of one complete edge.

    The capacitance grows a lot when the transistor turns on, and a Liberty file can hold only one
    value. This one makes the delays too long, so a design flow stays on the safe side.
    """
    used = (t > time - slew / 0.4) & (t < time + slew / 0.4 + 3)
    # Subtract the DC current of the gate after the edge. It is small until the edge ends.
    after = current[used][-1] * (t[used][-1] - time - slew / 0.8)
    return abs(np.trapezoid(current[used], t[used]) - after) / VDD * 1e3


def noise(bench, cell, pin):
    """Return the levels and noise margins, with a slow sweep of one input."""
    side = SIDE[cell.name[:3]]
    lines = [bench.call(cell.name, {"y": "y"} | {a: "in" if a == pin else a for a in cell.inputs})]
    lines += ["Vin in 0 0", *(f"V{a} {a} 0 {side}" for a in cell.inputs if a != pin)]
    rows = bench.run(lines, f"dc Vin 0 {VDD} 0.01", "v(y) i(Vdd)")
    vin, y = rows[:, 0], rows[:, 1]
    if cell.name.startswith("buf"):  # The output follows the input.
        found = measure(vin, VDD - y)
        low, high = float(y[0]), float(y[-1])
        first, last = found["nml_V"] + found["vol_V"], found["voh_V"] - found["nmh_V"]
        steep = float(vin[np.argmax(np.gradient(y, vin))])
        found |= {"voh_V": high, "vol_V": low, "vm_V": steep}
        found |= {"nml_V": first - low, "nmh_V": high - last}
    else:
        found = measure(vin, y)
    return found | {"power_in_high_mW": -rows[-1, 2] * VDD * 1e3}


def delay(bench, cell, pin, slew, load):
    """Return {quantity: value} in ns and pF for both edges of one input."""
    side, k = SIDE[cell.name[:3]], bench.stretch
    before = 1 + slew  # ns. A gate can switch before the middle of a slow input edge.
    first, second, end = 6 * k, 26 * k, 60 * k
    lines = [bench.call(cell.name, {"y": "y"} | {a: "in" if a == pin else a for a in cell.inputs})]
    lines += [f"Vin in 0 {edges([(first, 5), (second, 0)], slew)}", f"Cload y 0 {load}p"]
    lines += [f"V{a} {a} 0 {side}" for a in cell.inputs if a != pin]
    rows = bench.run(lines, f"tran 5p {end}n 0 {50 * k}p", "v(y) i(Vin)")
    t, y, i = rows[:, 0] * 1e9, rows[:, 1], -rows[:, 2]
    same = cell.name.startswith("buf")
    up, down = (first, second) if same else (second, first)
    rise, rise_time = edge(t, y, up - before, True)
    fall, fall_time = edge(t, y, down - before, False)
    return {
        "cell_rise": rise - up, "rise_transition": rise_time,
        "cell_fall": fall - down, "fall_transition": fall_time,
        "cap": edge_charge(t, i, first, slew),
    }  # fmt: skip


EDGE = 32.0  # ns, the clock edge under test
LATE = 14.0  # ns, the longest delay that still counts


def capture(bench, name, data, clk_slew=0.1, d_slew=0.1, load=0.1):
    """Clock data into a flip-flop, and return the time and the output.

    A first clock pulse at 8 ns stores the value that D has at the start.
    """
    nets = {"d": "d", "clk": "clk", "q": "q"}
    lines = [bench.call(name, nets), f"Cload q 0 {load}p", f"Vd d 0 {edges(data, d_slew)}"]
    lines += [f"Vclk clk 0 {edges([(8, 5), (16, 0), (EDGE, 5)], clk_slew)}"]
    rows = bench.run(lines, "tran 10p 50n 0 100p", "v(q)")
    return rows[:, 0] * 1e9, rows[:, 1]


def first_level(rising):
    """D must start at the other value. A line at 0 ns sets it."""
    return [] if rising else [(1, 5)]


def shortest(passes, low, high, steps=9):
    """Return the smallest value that passes, by bisection. low must fail and high must pass."""
    if not passes(high):
        raise RuntimeError(f"the flip-flop does not work even at {high} ns")
    for _ in range(steps):
        middle = (low + high) / 2
        low, high = (low, middle) if passes(middle) else (middle, high)
    return high


def setup_hold(bench, name, rising, clk_slew=0.1, d_slew=0.1, slower=None, hold=True, high=8.0):
    """Return (setup, hold, clock to Q, transition of Q) in ns for one value of D.

    With slower=None, the flip-flop passes if Q changes at all. With slower=1.1, the delay from
    the clock to Q can also grow by 10 %.
    """
    new, old = (VDD, 0.0) if rising else (0.0, VDD)
    start = first_level(rising)
    t, q = capture(bench, name, [*start, (EDGE - 12, new)], clk_slew, d_slew)
    middle, transition = edge(t, q, EDGE, rising)
    limit = (middle - EDGE) * slower if slower else LATE

    def passes(data):
        t, q = capture(bench, name, [*start, *data], clk_slew, d_slew)
        time = cross(t, q, HALF, EDGE - 1, rising)
        return time is not None and time - EDGE < limit and (q[-1] > HALF) == rising

    setup = shortest(lambda x: passes([(EDGE - x, new)]), -2.0, high)
    result = [setup]
    if hold:
        result.append(shortest(lambda x: passes([(EDGE - 12, new), (EDGE + x, old)]), -4.0, 4.0))
    return *result, middle - EDGE, transition


def latch_setup_hold(bench, name, rising, clk_slew, d_slew):
    """Return (setup, hold) in ns before and after the clock edge that closes the latch."""
    new, old = (VDD, 0.0) if rising else (0.0, VDD)

    def passes(data):
        lines = [bench.call(name, {net: net for net in ("d", "clk", "q")}), "Cload q 0 0.1p"]
        lines += [f"Vd d 0 {edges([*first_level(rising), *data], d_slew)}"]
        lines += [f"Vclk clk 0 {edges([(EDGE, 5)], clk_slew)}"]
        return (bench.run(lines, "tran 10p 50n 0 100p", "v(q)")[-1, 1] > HALF) == rising

    setup = shortest(lambda x: passes([(EDGE - x, new)]), -2.0, 8.0)
    return setup, shortest(lambda x: passes([(EDGE - 12, new), (EDGE + x, old)]), -4.0, 4.0)


def storage_delay(bench, name, source, slew, load):
    """Return the delays and transitions from the clock or from D to Q, for both values."""
    flip_flop = name.startswith("dff")
    k = bench.stretch * (2 if slew > 2 else 1)  # Slow edges need more time between them.
    clock = [(8, 5), (16, 0), (24, 5), (32, 0), (40, 5)]
    data = [(12, 5), (28, 0)]
    if source == "d":  # The latch is open all the time.
        clock, data, events = [], [(10, 5), (30, 0)], (10, 30)
    elif flip_flop:
        events = (24, 40)
    else:
        events = (16, 32)
    clock, data = ([(time * k, level) for time, level in x] for x in (clock, data))
    events = [time * k for time in events]
    lines = [bench.call(name, {net: net for net in ("d", "clk", "q")}), f"Cload q 0 {load}p"]
    lines += [f"Vd d 0 {edges(data, slew)}", f"Vclk clk 0 {edges(clock, slew)}"]
    rows = bench.run(lines, f"tran 10p {55 * k}n 0 {100 * k}p", "v(q)")
    t, q = rows[:, 0] * 1e9, rows[:, 1]
    rise, rise_time = edge(t, q, events[0] - 1 - slew, True)
    fall, fall_time = edge(t, q, events[1] - 1 - slew, False)
    return {"cell_rise": rise - events[0], "rise_transition": rise_time,
            "cell_fall": fall - events[1], "fall_transition": fall_time}  # fmt: skip


def input_cap(bench, cell, pin):
    """Return the capacitance of one input of a latch or a flip-flop in pF."""
    others = [f"V{a} {a} 0 0" for a in cell.inputs if a != pin]
    lines = [bench.call(cell.name, {a: a for a in cell.inputs}), *others]
    lines += [f"Vin {pin} 0 {edges([(6, 5)], 0.4)}"]
    rows = bench.run(lines, "tran 10p 20n 0 50p", "i(Vin)")
    t, i = rows[:, 0] * 1e9, -rows[:, 1]
    return edge_charge(t, i, 6, 0.4)


def static_power(bench, cell):
    """Return [(input levels, mW)] for each value of the inputs."""
    result = []
    for levels in itertools.product((0, 1), repeat=len(cell.inputs)):
        lines = [bench.call(cell.name, {a: a for a in cell.inputs})]
        lines += [f"V{a} {a} 0 {5 * v}" for a, v in zip(cell.inputs, levels, strict=True)]
        rows = np.atleast_1d(bench.run(lines, "op", "i(Vdd)"))
        result.append((levels, -rows[-1] * VDD * 1e3))
    return result


def table(name, template, rows):
    text = ", ".join('"' + ", ".join(f"{v:.4f}" for v in row) + '"' for row in rows)
    return f"        {name} ({template}) {{ values ({text}); }}"


CHECK_SLEWS = (0.1, 0.8)  # ns


def arc(points, related, extra):
    """Return the lines of one timing group. points[i][j] is for slew i and load j."""
    lines = ["      timing () {", f'        related_pin : "{related}";', *extra]
    for name in ("cell_rise", "rise_transition", "cell_fall", "fall_transition"):
        lines.append(table(name, "delay_table", [[p[name] for p in row] for row in points]))
    return [*lines, "      }"]


def liberty(pool, make_bench, library, corner, temp, areas):
    """Return the text of one Liberty file."""
    grid = list(itertools.product(SLEWS, LOADS))

    def sweep(measure_one):
        """Start the simulations of one arc, and return a function that waits for the table."""
        jobs = [pool.submit(measure_one, slew, load) for slew, load in grid]
        n = len(LOADS)
        return lambda: [[j.result() for j in jobs[i : i + n]] for i in range(0, len(jobs), n)]

    waiting = []
    for cell in CELLS:
        bench = make_bench(cell.name, corner, temp)
        power = pool.submit(static_power, bench, cell)
        if cell.function:
            arcs = {pin: sweep(lambda s, c, b=bench, x=cell, p=pin: delay(b, x, p, s, c))
                    for pin in cell.inputs}  # fmt: skip
            waiting.append((cell, power, arcs, None, None))
            continue
        flip_flop = cell.name.startswith("dff")
        sources = ("clk",) if flip_flop else ("clk", "d")
        arcs = {s: sweep(lambda slew, c, b=bench, n=cell.name, s=s: storage_delay(b, n, s, slew, c))
                for s in sources}  # fmt: skip
        checks = {}
        for rising, d_slew, clk_slew in itertools.product((True, False), CHECK_SLEWS, CHECK_SLEWS):
            if flip_flop:
                job = pool.submit(
                    setup_hold, bench, cell.name, rising, clk_slew, d_slew, slower=1.1
                )
            else:
                job = pool.submit(latch_setup_hold, bench, cell.name, rising, clk_slew, d_slew)
            checks[rising, d_slew, clk_slew] = job
        caps = {pin: pool.submit(input_cap, bench, cell, pin) for pin in cell.inputs}
        waiting.append((cell, power, arcs, checks, caps))

    def axis(values):
        return '"' + ", ".join(f"{v:g}" for v in values) + '"'

    lines = [
        f"/* FreeGAN standard cells, corner {corner}, {temp} C, {VDD:g} V. */",
        "/* Made by characterize.py. Do not edit this file. */",
        "/* The power is the static power only. In this logic, a gate with a low output always */",
        "/* draws a current. */",
        f"library (freegan_stdcell_{library}) {{",
        "  delay_model : table_lookup;",
        '  time_unit : "1ns";', '  voltage_unit : "1V";', '  current_unit : "1mA";',
        '  leakage_power_unit : "1mW";', '  pulling_resistance_unit : "1kohm";',
        "  capacitive_load_unit (1, pf);",
        f"  nom_process : 1.0;\n  nom_temperature : {temp};\n  nom_voltage : {VDD:g};",
        *(f"  {kind}_threshold_pct_{e} : 50.0;" for kind in ("input", "output")
          for e in ("rise", "fall")),
        *(f"  slew_{side}_threshold_pct_{e} : {v}.0;" for side, v in (("lower", 30), ("upper", 70))
          for e in ("rise", "fall")),
        f"  default_max_transition : {SLEWS[-1]};",
        "  lu_table_template (delay_table) {",
        "    variable_1 : input_net_transition;", "    variable_2 : total_output_net_capacitance;",
        f"    index_1 ({axis(SLEWS)});", f"    index_2 ({axis(LOADS)});", "  }",
        "  lu_table_template (check_table) {",
        "    variable_1 : constrained_pin_transition;", "    variable_2 : related_pin_transition;",
        f"    index_1 ({axis(CHECK_SLEWS)});", f"    index_2 ({axis(CHECK_SLEWS)});", "  }",
    ]  # fmt: skip
    for cell, power, arcs, checks, caps in waiting:
        lines += [f"  cell ({cell.name}) {{", f"    area : {areas[cell.name]:.1f};"]
        for levels, value in power.result():
            pairs = zip(cell.inputs, levels, strict=True)
            when = "&".join(a if v else f"!{a}" for a, v in pairs)
            when = f'when : "{when}"; ' if when else ""
            lines.append(f"    leakage_power () {{ {when}value : {value:.4f}; }}")
        flip_flop = cell.name.startswith("dff")
        if checks and flip_flop:
            lines.append('    ff (IQ, IQN) { next_state : "d"; clocked_on : "clk"; }')
        elif checks:
            lines.append('    latch (IQ, IQN) { data_in : "d"; enable : "!clk"; }')
        tables = {source: wait() for source, wait in arcs.items()}
        for pin in cell.inputs:
            if caps:
                cap = caps[pin].result()
            else:
                # During the slowest edge, the DC current of the gate is a part of the charge.
                cap = np.mean([p["cap"] for row in tables[pin][:-1] for p in row])
            lines += [f"    pin ({pin}) {{", "      direction : input;"]
            lines += [f"      capacitance : {cap:.4f};"]
            if checks and pin == "clk":
                lines.append("      clock : true;")
            if checks and pin == "d":
                for kind, index in (("setup", 0), ("hold", 1)):
                    lines += ["      timing () {", '        related_pin : "clk";',
                              f"        timing_type : {kind}_rising;"]  # fmt: skip
                    for rising, name in ((True, "rise"), (False, "fall")):
                        rows = [[checks[rising, d, c].result()[index] for c in CHECK_SLEWS]
                                for d in CHECK_SLEWS]  # fmt: skip
                        lines.append(table(f"{name}_constraint", "check_table", rows))
                    lines.append("      }")
            lines.append("    }")
        (out,) = cell.outputs
        function = cell.function.get(out, "IQ")
        lines += [f"    pin ({out}) {{", "      direction : output;"]
        lines += [f'      function : "{function}";', f"      max_capacitance : {LOADS[-1]};"]
        for source, points in tables.items():
            if cell.function:
                sense = "negative_unate" if function.startswith("!") else "positive_unate"
                extra = [f"        timing_sense : {sense};"]
            elif source == "clk":
                kind = "rising_edge" if flip_flop else "falling_edge"
                extra = [f"        timing_type : {kind};"]
            else:
                extra = ["        timing_sense : positive_unate;"]
            lines += arc(points, source, extra)
        lines += ["    }", "  }"]
    return "\n".join([*lines, "}", ""])


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--only", help="noise, or the name of one library")
    args = parser.parse_args()
    osdi = (args.build / "mvsg.osdi").resolve()
    os.environ["OMP_NUM_THREADS"] = "1"
    text = (HERE / "freegan_stdcell_wires.cir").read_text(encoding="utf-8")
    circuits = {
        name: body
        for body, name in re.findall(r"(^\.SUBCKT (\S+) .*?^\.ENDS \S+$)", text, re.M | re.S)
    }
    areas = {n: float(a) for n, a in re.findall(r"^\* area (\S+) ([\d.]+) um2$", text, re.M)}

    def make_bench(name, corner, temp):
        return Bench(osdi, circuits[name], corner, temp)

    with ThreadPoolExecutor(os.cpu_count()) as pool:
        if args.only in (None, "noise"):
            jobs = [
                (cell, pin, corner, temp)
                for cell in CELLS if cell.function and cell.inputs
                for pin in cell.inputs for corner in CORNERS for temp in TEMPERATURES
            ]  # fmt: skip
            found = list(pool.map(lambda j: noise(make_bench(j[0].name, *j[2:]), *j[:2]), jobs))
            path = args.out / "noise_margins.csv"
            with open(path, "w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file, lineterminator="\n")
                writer.writerow(["cell", "input", "corner", "temp_C", *found[0]])
                for (cell, pin, corner, temp), row in zip(jobs, found, strict=True):
                    values = [f"{value:.3f}" for value in row.values()]
                    writer.writerow([cell.name, pin, corner, temp, *values])
            for name in ("nml_V", "nmh_V"):
                k = int(np.argmin([row[name] for row in found]))
                cell, pin, corner, temp = jobs[k]
                value = found[k][name]
                print(f"smallest {name}: {value:.2f} V, {cell.name} {pin} {corner} {temp} C")
        for library, (corner, temp) in LIBRARIES.items():
            if args.only in (None, library):
                path = args.out / f"freegan_stdcell_{library}.lib"
                content = liberty(pool, make_bench, library, corner, temp, areas)
                path.write_text(content, encoding="utf-8")
                print(f"Wrote {path.name}")


if __name__ == "__main__":
    main()
