# Prediction test F: published gate drivers

**Status:** Not started. We wrote the rules on this page before anybody in this project opened the measured results.

Two papers of one laboratory have measured circuits with a power transistor. The question is: **can `hemt_p` and the method of this kit predict them?**

## Sources

| Source | Closed until step 5 |
|---|---|
| `yamashita2018driver` | Figs. 12, 16, and 17, Table IV, and all text about them |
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
