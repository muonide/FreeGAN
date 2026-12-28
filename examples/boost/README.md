# Boost converter

A small power converter that makes about 47 V from 24 V, for a load of 0.8 W. The switch, its [gate driver](../../libs/power/README.md), and the logic that controls it are on one FreeGaN chip. All numbers on this page come from simulations. Nobody has made this chip.

![Circuit of the boost converter](circuit.svg)

| File | Content |
|---|---|
| `boost.py` | The script that draws the chip and writes its schematic |
| `boost.gds`, `boost.cir` | The layout and the schematic. They pass DRC and LVS. |
| `extract.py`, `control_wires.cir` | The wire capacitance of the control logic |
| `simulate.py`, `results.csv` | The steady state in 64 cases, with the losses |
| `startup.py`, `startup.csv` | The start, and what happens when you use the converter wrongly |
| `plot.py` | The script that draws the plots on this page |

## How it works

An inductor keeps its current flowing. The converter uses this in two steps, one million times per second:

1. **The switch is on.** The inductor lies between 24 V and the ground, so its current rises. The rectifier blocks, and the capacitor alone feeds the load.
2. **The switch is off.** The current must go somewhere, so it pushes through the rectifier into the output. For this, the inductor lifts the switch node above the output voltage.

![Voltages and currents in two periods](waves.png)

In the steady state, the current must fall as much as it rises. The switch is on for a part D of each period, and this gives the output voltage:

```text
24 V × D = (Vout − 24 V) × (1 − D),  so  Vout = 24 V / (1 − D)
```

With D = 0.5, this is 48 V. The simulation gives 47.2 V, because the rectifier, the switch, and the winding of the inductor take a part of the voltage.

## The control logic

The logic must make a signal that is high for exactly half of the time. A flip-flop that changes its state at each rising clock edge does this, with any clock that has a steady period. This is why the clock has 2 MHz and the switch has 1 MHz.

| Part | Job |
|---|---|
| Flip-flop and inverter | They divide the clock by two. The inverter feeds the opposite of `q` back to the input `d`. |
| NOR gate | `pwm` = not (`q` or `stop`). A high `stop` holds the switch off. |
| [Gate driver](../../libs/power/README.md) | It charges and discharges the gate of the switch, with 6.5 V. |

The gates have the sizes of the [standard cells](../../libs/stdcell/README.md). There are 25 transistors in the control logic, 4 in the driver, and the switch.

The duty cycle is fixed, so this is an open-loop converter. The output follows the input, and nothing corrects it. A closed loop needs a comparator and a voltage reference, which the kit does not have yet.

![Layout of the chip](boost.png)

The chip is 464 µm wide and 173 µm high, without pads.

## Why these values

The switch sets the limits. It is 1 mm wide, because metal1 is too thin for a wider one. The gate driver is checked up to 50 mA.

| Choice | Value | Reason |
|---|---|---|
| Output voltage | 48 V, nominal | It is half of the 100 V at which the transistor breaks down. |
| Input voltage | 24 V | A common supply. It needs D = 0.5, which is the easiest signal to make. |
| Load | 2.7 kΩ, 0.8 W | The mean inductor current is then 36 mA, which leaves room for the ripple below 50 mA. |
| Frequency | 1 MHz | A lower frequency needs a larger inductor. A higher one has more switching losses, and comes close to the resonance of the inductor. |
| Inductor | 680 µH | The ripple is 24 V × 0.5 µs / 680 µH = 18 mA. The peak is half of this above the mean: 44 mA. |
| Capacitor | 100 nF | It feeds 17.5 mA to the load for 0.5 µs, so the output falls by 0.09 V. A larger one needs more current at the start. |

The inductor, the capacitor, and the rectifier are not on the chip. The inductor and the capacitor are much too large for it, and the kit has no model or layout of a power diode. The simulation uses these parts:

| Part | Values in the simulation | Source |
|---|---|---|
| Inductor | 680 µH, 2.2 Ω, and 4.75 pF between its ends, which gives the published resonance at 2.8 MHz | `lps6235datasheet`, 680 µH type |
| Rectifier, a 100 V Schottky diode | A diode model through 0.25 V at 0.1 mA, 0.45 V at 10 mA, and 1 V at 250 mA. 10 pF at 0 V and 6 pF at 1 V | `bat46wdatasheet` |
| Capacitor | 100 nF and 10 mΩ | An assumption. Buy a type that still has 100 nF at 48 V, because many ceramic capacitors lose capacitance with voltage. |
| Wires | 1 nH in each pin of the chip, and 5 nH through the rectifier and the capacitor | An assumption |

## Results

| Quantity | Limit | Typical | Range of all 64 cases |
|---|---|---|---|
| Output voltage | 44 V to 50 V | 47.2 V | 46.3 V to 49.8 V |
| Ripple of the output | — | 0.09 V | 0.09 V |
| Duty cycle | 0.48 to 0.52 | 0.50 | 0.50 to 0.51 |
| Highest inductor current | 50 mA | 44 mA | 42 mA to 48 mA |
| Highest drain voltage | 80 V | 48.1 V | 47.1 V to 50.7 V |
| Drain voltage at the end of the on time | 1.5 V | 0.28 V | 0.19 V to 0.63 V |
| Highest gate voltage | 7 V | 6.51 V | 6.17 V to 6.83 V |
| Gate voltage after the turn-off | 2.5 V | 0.21 V | 0.11 V to 0.46 V |
| Efficiency with the logic and the driver | — | 92 % | 86 % to 94 % |
| Efficiency without them | — | 96 % | 95 % to 97 % |

The first 61 cases are the [conditions of the gate driver](../../libs/power/README.md#conditions): five corners, −40 °C to 150 °C, both supplies ± 5 %, and a shifted threshold voltage. The last three cases have the highest inductor current, with an input that is 5 % higher and an inductor that is 20 % smaller. The parts beside the chip always stay at 25 °C.

At each turn-on, the switch also discharges the capacitances at the switch node. This gives a spike of 0.13 A for a few nanoseconds.

### Where the power goes

The converter takes 896 mW from its three supplies, and 826 mW reach the load. The other 70 mW are lost:

![Losses of the converter](losses.png)

**The logic and the driver take more than half of the loss.** Their d-mode loads draw current all the time, see [the standard cells](../../libs/stdcell/README.md#how-the-gates-work). Their power stays the same for a larger converter, so its efficiency would be higher. For a small one like this, each extra gate counts. In the fast corner at −40 °C, they take 107 mW, and the efficiency is only 86 %.

### Why you can trust the steady state

- **It is reached.** A simulation from zero needs hundreds of periods. `simulate.py` starts close to the end, measures the change in one period, and corrects its start. The output is then less than 0.05 V away from its final value in all cases. The slow start below has 2300 periods in one run, and no such correction. It ends at 47.2 V, which is 0.1 V less. That simulation leaves out the control logic, so its edges are a little different.
- **The energy balance closes.** The output power plus the four losses of the power path is equal to the input power, within 0.3 % in all cases.
- **Two simulators agree.** In the typical case, ngspice and Xyce give the same voltages and powers within 1 %. Only the spike at the turn-on differs a little more.

## Start it slowly

At the start, the output capacitor is empty. If the full input comes at once, the inductor current rises far above the limit. If the input rises slowly, the output follows it, and the capacitor needs only a few milliamperes more.

![Slow and fast start](startup.png)

| What happens | Highest inductor current | Highest output voltage | Result |
|---|---|---|---|
| The input rises in 2 ms | 49 mA | 47.5 V | Inside the limits |
| The input rises in 0.2 ms | 97 mA | 49.7 V | Two times the current limit |
| The input rises in 1 µs | 362 mA | 57.9 V | The switch cannot carry the current, and takes up to 10 W |
| The input is on, and then `stop` goes low | 217 mA | 57.2 V | The same |
| The load is lost | 21 mA | 90 V after 2.3 ms, and still rising | Above 80 V after 1.6 ms |
| The clock stops while the switch is on | 242 mA after 6 µs | 47.3 V | The switch stays on, and takes 9 W |

These cases use the typical transistors at 25 °C. `startup.py` leaves out the control logic, except in the last case.

Use this order:

1. Hold `stop` high.
2. Switch on the 5 V supply, and then the 6.5 V supply. Without 5 V, the gate driver turns the switch on.
3. Start the clock. Then set `stop` low.
4. Raise the input from 0 V to 24 V, in 2 ms or more.

To switch the converter off, lower the input first.

**Never do this:**

- **Do not remove the load.** The inductor brings some energy to the output in every period, and without a load it stays there. The output rises above the limit of the switch. Keep the load between 2.7 kΩ and 10 kΩ. In a real circuit, put a 56 V Zener diode across the output.
- **Do not stop the clock while `stop` is low.** If the switch is on at that moment, it stays on. The current then rises by 35 mA each microsecond until the transistor limits it.

## Run it

Run these commands in the [FreeGaN container](../../docker/README.md), from the top of the repository:

```bash
models/mvsg/build.sh build/mvsg
examples/boost/simulate.py build/mvsg --only typical
```

The second command takes about 20 seconds. Without `--only typical`, the script simulates all 64 cases in about 10 minutes, and writes `results.csv`. `startup.py` takes about 40 minutes.

After a change of the layout, run these commands too:

```bash
klayout -b -r examples/boost/boost.py
examples/boost/extract.py
tests/power/run_boost.py build/mvsg
```

## Limits of this design

- **The model has no trapping.** After each blocking phase, a real GaN transistor has a higher on-resistance for some time. `imec2025brochure` states less than 25 %. Here this is less than 1 mW, because the loss of the switch while it is on is only 4 mW.
- **Only the switch has metal with resistance.** Metal1 adds 19 % to its on-resistance, see [power_device.md](../../docs/power_device.md#layout). The other wires have no resistance. Connect the ground of the switch at the right end of its source bar. The label `gnd` is at the left end of the chip, and the 5 µm wide line between them would add about 19 Ω.
- **The logic is probably too fast.** The [prediction tests](../../validation/README.md) show this. At 1 MHz it matters little, because each delay is a small part of a period.
- **The losses in the core of the inductor are missing.** The data sheet gives no value for them. They can be as large as the loss in the winding, or larger.
- **The logic pair and the power transistor come from two laboratories.** No public source shows both on one chip.
- **There is no protection.** Nothing on the chip stops a high current, a high output voltage, or a wrong order of the supplies.
- **It is small.** A converter for more power needs a wider switch, and the kit has no rules yet for the thick metal that it needs.
