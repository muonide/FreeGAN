# Prediction test F: published gate drivers

**Status:** In progress. We wrote the rules on this page before anybody in this project opened the measured results. The Git history shows the order.

Two papers of one laboratory have measured circuits with a power transistor. The question is: **can `hemt_p` and the method of this kit predict them?**

## Sources

| Source | Closed until step 5 |
|---|---|
| `yamashita2018driver` | Figs. 2, 12, 16, and 17, Tables IV, VI, and VII, and all text about them |
| `you2019mvsg` | Figs. 9 and 11, and all text about them |

## What we knew before the test

- The fit of `hemt_p` uses transistor data from both papers. So this test is about the circuits, not about a new process.
- An earlier work step saw the descriptions of the circuits, the operating conditions, and one result: the simulation of the authors of `yamashita2018driver` has an average error of 12.1 %.
- We have seen no measured waveform, delay, or switching time.
- The design in [libs/power/](../libs/power/README.md) was made without the two papers. It is not a copy of the published driver, and we cannot compare the two directly.

## Order of the work

1. Commit this page.
2. Read the schematics, the transistor sizes, the supplies, and the load of the published circuits. A script or a second person hides the closed parts.
3. Commit the netlists, and each assumption about a value that the papers do not state. This includes the inductances of the test board.
4. Commit the predictions of every quantity that the text of step 2 names. Use the typical card at 25 °C. Also commit the range for a threshold voltage that is 0.28 V lower or 0.48 V higher.
5. Read the closed parts. After this step, change no card, no netlist, no prediction, and no limit.

If we see a measured value too early, we write it here and do not count it.

## Changes before the first look, 2026-12-28

We read the descriptions of the circuits with `read_circuits.py`, which hides sentences about results. They showed that the rules above need four changes. We made them before we saw any measured value.

1. **`yamashita2018driver` did not measure its integrated driver.** Its section on that circuit is a simulation of the authors. Figs. 16 and 17 and Table VI come from it, so they do not count. The measured circuit is a packaged power transistor of 150 mm with a commercial driver on a test board. It has a load resistor of 10.5 Ω at 50 V. This can test `hemt_p`, but not a gate driver of GaN transistors.
2. **That transistor has a gate-to-drain distance of 6 µm.** It is the 200 V type and not the 100 V type. `hemt_p` takes this distance as a parameter, and its capacitances come from a 200 V transistor, so the test is still possible. The range of step 4 does not change.
3. **Parts (a) and (b) of Fig. 9 in `you2019mvsg` are the schematic and the sizes.** Step 2 needs them. Only part (c) of Fig. 9 has the measured curves, and it stays closed.
4. **Table IV of `yamashita2018driver` names the switching times and defines them.** We read these names and definitions with every number hidden. The values stay closed.

## Assumptions and counted values, 2026-12-28

The papers do not state everything that a simulation needs. We made these choices before the first look. The script [predict_gate_driver.py](predict_gate_driver.py) has the two circuits and all values.

| Circuit | Source | Contents |
|---|---|---|
| **chip** | `you2019mvsg`, Fig. 9 | The GaN driver chip: a 70 mm power transistor and four driver transistors. 100 V, 4 A, 10 MHz. |
| **board** | `yamashita2018driver`, Fig. 11 | The packaged 150 mm transistor with the commercial driver MAX5048. 50 V, 10.5 Ω. |

**Counted values.** Each circuit has five: the rise time, the fall time, and the highest value of the gate voltage, the turn-on time, and the turn-off time. The definitions are those of Fig. 13 in `yamashita2018driver`. The turn-on time goes from 10 % of the gate voltage to 10 % of the drain voltage. The turn-off time goes from 90 % to 90 %. **The test passes if at least 8 of 10 values are inside.** If a figure is too coarse to read a time within 15 %, we leave that value out and say so, and the limit stays at 80 %.

**The gate supply is unknown.** Both papers leave it out. We predict all values for supplies from 5 V to 8 V. After the first look, the steady gate voltage of the measurement selects the supply, with a linear interpolation. So the steady gate voltage is an input and does not count. If it is outside the range, we run the script at that supply and change nothing else.

**The package capacitance from drain to source is probably a misprint.** Table III gives 0.9 nF, and 0.4 pF and 0.8 pF for the other two. With 0.9 nF, the drain of the chip rises too slowly to reach its 100 V at 10 MHz, and the package loses 90 W. **The counted prediction uses 0.9 pF.** We also predict all values with 0.9 nF, and we will report both results.

Other assumptions:

- The chip has a load of 25 Ω (100 V and 4 A). It has the package, the wires, and the parasitic components of Figs. 14 and 15 in `yamashita2018driver`, which describes the same chip.
- The input signals of the chip have the gate supply as their high level, because `yamashita2018driver` says that the driver needs only one supply. Their edges are 3 ns. The duty cycle is 50 %. The bootstrap diode has a forward voltage of about 0.3 V.
- The voltages of the chip are those inside the package. The voltages of the board are those at the pins.
- The board has pulses of 200 ns, so that the gate voltage settles.
- The MAX5048 has a pull-up of 2.2 Ω, a pull-down of 0.3 Ω, and output edges that give the rise and fall times of its datasheet with 1 nF.
- The driver transistors use the card of `gate_region` without field-plate capacitances, because we have no data for them.
- The substrate and the probes add no capacitance.

The script also changes the most important assumptions one at a time, to show their effect. These results do not count.

**The transistor of the board is not like `hemt_p`.** Its paper shows its curves in Fig. 8, which is not a circuit result. At 3.5 V on the gate and 5 V on the drain, it carries 6.3 A, and `hemt_p` with the same size carries 0.4 A. [fit_tested_transistor.py](fit_tested_transistor.py) compares all points, and it makes a second card with a difference of 6.3 %. The counted prediction uses `hemt_p`, as the rules say. The prediction with the second card shows how much of the error comes from the transistor.

**One circuit stays closed.** Fig. 11 of `you2019mvsg` is a half-bridge without transistor sizes, so nobody can predict it. We do not open it.

**We changed one assumption after our own first simulation, still before the first look.** The input signals had 5 V at first. Then the driver chip turned itself on and off again for supplies of 7.5 V and 8 V: the inductance of the source lead lifts the source by more than 2 V, and 5 V are no longer enough for the first stage. A driver with that fault would not have been published. A prediction with 5 V at a supply of 6 V stays in the list of effects.

### What we saw too early

No measured time or voltage. These items came with the descriptions:

- The labels of the axes in Figs. 2 and 12 of `yamashita2018driver`, for example 0 V to 8 V for the gate.
- The signs of some differences between simulation and measurement in Table IV, but no number.
- The statement that the driver chip permits duty cycles up to 91.4 %, which comes from a simulation of the authors.
- The statement in `you2019mvsg` that the simulation reproduces its waveforms well.

## Predictions, 2026-12-28

All 77 cases are in [gate_driver/predicted.csv](gate_driver/predicted.csv). We committed them before the first look. An empty result (`nan`) means that the voltage does not reach the level in time. This is the counted prediction at three of the supplies:

| Circuit | Supply | Highest gate voltage | Gate rise | Gate fall | Turn-on | Turn-off |
|---|---|---|---|---|---|---|
| chip | 6 V | 6.93 V | 9.0 ns | 1.1 ns | 6.7 ns | 3.8 ns |
| chip | 7 V | 8.45 V | 6.5 ns | 0.7 ns | 4.3 ns | 3.8 ns |
| chip | 8 V | 10.05 V | 5.6 ns | 0.5 ns | 3.7 ns | 3.8 ns |
| board | 6 V | 6.00 V | 43.4 ns | 22.0 ns | 27.6 ns | 15.7 ns |
| board | 7 V | 6.99 V | 36.9 ns | 22.8 ns | 20.4 ns | 16.7 ns |
| board | 8 V | 7.98 V | 33.4 ns | 23.4 ns | 16.3 ns | 17.6 ns |

- A time ends at the first crossing of its level. Near 5 V, the gate rise time of the board jumps from 12 ns to 50 ns, because a small bump sometimes crosses the 90 % level.
- Xyce with a three times smaller tolerance gives the same values for the chip, and Xyce and ngspice agree within 0.2 % for the board (`--check`). ngspice stops at the edges of the chip, so we have no second simulator there.
- [compare_gate_driver.py](compare_gate_driver.py) makes the comparison. We wrote it before the first look.

## Models

- The power transistor is `hemt_p`. Its fit does not change.
- The transistors of the published drivers are from the imec process. Do not use `hemt_e` or `hemt_d` for them. Use a card from `gate_region` in `models/fit/power_targets.yaml`, with the published lengths.
- If a circuit has a device without a card, for example a resistor, use its published value.

## Limits

| Quantity | Limit | Reason |
|---|---|---|
| Delay, rise time, and fall time | 30 % | The limit of test B |
| Steady voltages and peak gate voltage | 10 % | Our choice. At 7 V, this is less than 1 V. |
| Losses and energies | 30 % | Our choice. They follow the times. |

- **The test passes if at least 80 % of all counted values are inside their limits.** We also give the result of each paper alone.
- We also report the average error, to compare it with the 12.1 % of the authors. This is not a limit.
- A value inside the range of step 4 does not count as a pass, because a wide range can cover any value.
- A steady voltage that equals a supply does not count.
