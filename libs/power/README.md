# Gate driver

A gate driver from the transistors of the logic, with the [100 V transistor](../../docs/power_device.md) that it switches on the same chip. Its input is a 5 V logic signal. A high input turns the power transistor on.

![Layout of the power stage](power_stage.png)

| File | Content |
|---|---|
| `gate_driver.py` | The script that draws the layouts and writes the schematics |
| `gate_driver.gds`, `gate_driver.cir` | The cells `gate_driver` and `power_stage` |
| `extract.py`, `gate_driver_wires.cir` | The wire capacitance of the driver |
| `simulate.py`, `results.csv` | The check against the limits, in 61 cases |
| `metal.py`, `hemt_p_wires.cir` | The resistance of the metal in the power transistor |
| `compare_options.py`, `options.csv` | The other supplies and circuits that we tried |
| `plot.py`, `switching.png` | The picture of the two edges |

## How it works

The driver is two inverters. Each one has an e-mode switch at the bottom and a d-mode load at the top, like the [first inverter](../../examples/inverter/README.md).

| Stage | Supply | Switch | Load | Job |
|---|---|---|---|---|
| 1 | `vdd`, 5 V | 18 µm | 6 µm | The logic cell `inv_x1`. It inverts the input, so that the driver as a whole does not invert. |
| 2 | `vdr`, 6.5 V | 288 µm | 36 µm | It charges and discharges the gate of the power transistor. |

- **The load of stage 2 sets the turn-on.** It gives an almost constant current, so a wider load gives a faster edge.
- **The switch of stage 2 holds the gate down.** When the drain voltage rises, it pushes a current through the gate-to-drain capacitance into the gate. The switch must take this current, or the power transistor turns on again. For this reason, it is eight times wider than the load.

![Gate and drain voltage at the two edges](switching.png)

At turn-on, the gate voltage stops at about 3.9 V for some time. This is the Miller plateau: all the current of the load now goes into the gate-to-drain capacitance, while the drain voltage falls.

## Why the driver has its own supply

The power transistor has a threshold voltage of 2.3 V. With a gate voltage of 5 V, it still works in the typical case. But in the slowest case, it cannot carry 50 mA, and its drain stays at 50 V. [Decision 0006](../../docs/decisions/0006-gate-driver.md) compares the supplies and the circuits.

The logic transistors stay inside their limits. Their gates see only the 5 V signals, and the gate limit is 6 V. Only their drains see 6.5 V, and the drain limit is 15 V.

## Conditions

| Condition | Value |
|---|---|
| Power transistor | `hemt_p`, 1 mm wide |
| Bus voltage and current | 50 V and 50 mA, with an inductive load |
| Supplies | 5 V and 6.5 V, both ± 5 % |
| Temperature | −40 °C to 150 °C |
| Corners of the driver | `tt`, `ff`, `ss`, `fs`, and `sf` |
| Threshold voltage of `hemt_p` | −0.28 V and +0.57 V from the card |
| Inductance | 1 nH in each supply line and in the ground line, an assumption for a package |

`hemt_p` has no corners yet. So we shift its threshold voltage down by the spread of the logic transistors, 0.28 V. On the upper side, we use the highest value that the laboratory publishes, 2.9 V (`imec2025brochure`). This is 0.57 V above the card.

## Results

All 61 cases are inside the limits.

| Quantity | Limit | Typical | Range of all cases |
|---|---|---|---|
| Highest gate voltage of `hemt_p` | 7 V | 6.51 V | 6.17 V to 6.83 V |
| Lowest gate voltage of `hemt_p` | −4 V | 0.06 V | −0.02 V to 0.23 V |
| Highest gate voltage in the driver | 6 V | 5.02 V | 4.76 V to 5.33 V |
| Lowest gate voltage in the driver | −4 V | −0.93 V | −0.94 V to −0.68 V |
| Output low | 1 V | 0.11 V | 0.04 V to 0.26 V |
| Supply minus output high | 0.05 V | 0.00 V | 0.00 V to 0.02 V |
| Gate voltage while the drain rises by 50 V in 1 ns | 2.5 V | 1.22 V | 0.78 V to 2.21 V |
| Drain voltage in the on state | 1.5 V | 0.47 V | 0.32 V to 1.01 V |
| Delay to turn on | 40 ns | 4.4 ns | 2.1 ns to 17.0 ns |
| Delay to turn off | 15 ns | 3.2 ns | 1.6 ns to 10.3 ns |
| Fall time of the drain voltage | — | 2.5 ns | 1.0 ns to 11.4 ns |
| Rise time of the drain voltage | — | 1.0 ns | 0.9 ns to 2.5 ns |
| Power of the driver, switch off | — | 30 mW | 7 mW to 80 mW |
| Power of the driver, switch on | — | 3.5 mW | 0.8 mW to 9.6 mW |

- The 7 V limit comes from p-GaN gates of the laboratory that published the power transistor, for a life of 10 years at 150 °C (`millesimo2021tdgb`). The other gate limits are ratings of a commercial 15 V part (`epc2040datasheet`).
- With the low threshold voltage, the gate can rise up to 0.1 V above the threshold voltage while the drain rises by 50 V in 1 ns. The transistor then lets through less than 2 % more charge than its capacitances alone. With a switch of 108 µm in stage 2, it was up to 58 % more.
- The other limits are our choice. We made them after the first trials, so they are a check for later changes and not a prediction. The first complete design had a switch of 108 µm in stage 2. It failed the limit of 2.5 V in 30 of the 61 cases, with up to 4.4 V. The wider switch corrected this.
- ngspice and Xyce agree in the typical case and in two extreme cases.

## Rules for its use

1. **Switch the 5 V supply on first, and off last.** Without it, stage 1 cannot hold stage 2, and the output of the driver goes to 6.5 V. The power transistor then turns on, although the input is low.
2. **Do not go above 50 mA.** In the slowest case, 100 mA is too much for the power transistor: its drain voltage stays at 15 V in the on state.
3. **Connect the ground at the right end of the source bar, with a wide wire.** The driver has a ground line that is only 5 µm wide. If the current of the power transistor goes through it to the left end of the cell, it adds about 8 Ω. This is more than the transistor itself.
4. **Keep the 6.5 V supply within 5 %.** The highest gate voltage is only 0.17 V below the limit.
5. **Do not overload the power transistor.** Too much current makes its drain voltage rise while the gate is high. The gate voltage then rises above the supply. A test with 0.5 A gave 7.1 V, with the highest supply.

[The boost converter](../../examples/boost/README.md) is an example of its use.

## Run it

Run these commands in the [FreeGAN container](../../docker/README.md), from the top of the repository:

```bash
models/mvsg/build.sh build/mvsg
libs/power/simulate.py build/mvsg --only typical
```

Without `--only typical`, the script runs all the cases in about one minute, and writes `results.csv`.

After a change of a size in `gate_driver.py`, run these commands too:

```bash
klayout -b -r libs/power/gate_driver.py
libs/power/metal.py
libs/power/extract.py
tests/power/run_driver.py build/mvsg
```

## Limits of this design

- **It is a prediction of a combination that nobody has made.** The logic pair and the power transistor come from two laboratories.
- **The delays are probably too short.** The logic model is probably too fast, see [limitations.md](../../docs/limitations.md#speed).
- **The model has no trapping.** A real power transistor has a higher on-resistance after it blocks a high voltage.
- **Some of the range is an extrapolation.** The cards of the logic transistors come from curves up to a drain voltage of 5 V, and nothing comes from curves below 25 °C.
- **It uses static power.** The load of stage 2 is always on. At 6.5 V, it takes about 27 mW of the 30 mW in the off state.
- **Some wires have no resistance.** The simulation has the metal of the source and the drain of the power transistor, see [power_device.md](../../docs/power_device.md#layout). The gate line and the gate fingers add a delay that it does not have.
- **It is for about 1 mm.** Metal1 is too thin for a much wider transistor. For a wider one, the kit first needs rules for the thick upper metals. Then make both transistors of stage 2 wider by the same factor.
- **There is no protection.** The driver does not check its supplies, the current, or the temperature.
