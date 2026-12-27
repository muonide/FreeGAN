# Prediction test

This test asks one question: **how well do models that come only from published transistor curves predict published circuits?**

We wrote the rules on this page before we ran the test. The Git history shows the order.

## Rules

1. The model fit uses only curves of single transistors. It never uses a value from a circuit.
2. We commit the cards, the corners, and the wiring data before we compare them with a circuit.
3. After the first comparison, we do not change them for this round. A later change starts a new round, and the results of the first round stay in the repository.
4. We report every case, also the failed ones.

## What we knew before the test

The test is not fully blind, because we chose the sources and read them.

| Data | What we knew when we wrote the rules |
|---|---|
| Inverters of `jia2021inverter` | We had read the three tables in this directory. We had no card of the d-mode load, and we had not simulated these inverters. |
| Ring oscillators of `yuan2022thesis` at 25 °C | We knew both published delays at 5 V, 0.21 ns and 0.31 ns, and one at 4 V, 0.175 ns. We also knew that an early card gave 0.17 ns at 5 V without wires. |
| All other circuits of `yuan2022thesis` | We knew the topics of the figures and a few numbers from the text, but we had not read any point of the curves. |

## Test A: inverters of another process

`jia2021inverter` gives tables for nine cases on one wafer. The load has its gate tied to its source.

| Item | Value |
|---|---|
| Load | `jia2021_d`, 14 µm wide, 1.5 µm long |
| Switch | `jia2021_e`, 1.8 µm long. The published ratio of W/L sets its width. |
| Cases | Four width ratios, three supply voltages, and four temperatures |
| Published values | `published_inverters.csv` |

## Test B: circuits of the FreeGaN process

These circuits use `hemt_e` and `hemt_d`, 36/2 µm and 12/2 µm. We commit the predictions before we read the figures.

| Quantity | Figure in the thesis |
|---|---|
| Delay of one stage of the 7-stage ring oscillator, 4 V to 6 V, 25 °C | 4-3(b) |
| Delay of one stage against temperature, 5 V, up to 150 °C | 3-8 and 4-3(d) |
| Transfer curve of the inverter, 5 V, 25 °C | 3-7(a) |

The prediction of the ring oscillator includes the wires of a FreeGaN layout. The layout of the published circuit is not public, so its wires can differ.

## How we measure

- **Output high** and **output low** are the output voltages at an input of 0 V and of the supply voltage.
- **Switching point** is the input voltage that equals the output voltage.
- **Gain** is the steepest slope of the transfer curve.
- **Noise margins** use the two points where the slope is −1.
- **Delay of one stage** is the period divided by twice the number of stages.

## Limits

| Quantity | Limit | Reason |
|---|---|---|
| Switching point and noise margins | 0.19 V | Two standard deviations of the threshold voltage on one published wafer, 0.094 V in `yuan2022thesis`, Section 2.4 |
| Output low | 0.05 V | Our choice. It is less than a tenth of each published noise margin |
| Gain | 30 % | The published curve has few points on the steep part |
| Delay | 30 % | The two published values for the same circuit differ by 48 % |
| Ratio of two delays of one figure | 15 % | A ratio does not depend on the unknown wires of the published circuit |

We also report if the published value lies between the slowest and the fastest corner. This does not count as a pass, because wide corners can cover any value.

## Results of test A

Round 1, 2026-12-27. `results_inverters.csv` has every value.

| Quantity | At 25 °C, 6 cases | RMS error | At 100 °C to 200 °C, 3 cases | RMS error |
|---|---|---|---|---|
| Output low | 6 of 6 inside the limit | 0.03 V | 3 of 3 inside the limit | 0.01 V |
| Switching point | 6 of 6 inside the limit | 0.04 V | 1 of 3 inside the limit | 0.20 V |
| Noise margin, high | 6 of 6 inside the limit | 0.03 V | 1 of 3 inside the limit | 0.25 V |
| Noise margin, low | 6 of 6 inside the limit | 0.14 V | 0 of 3 inside the limit | 0.30 V |
| Gain | 2 of 6 inside the limit | 43 % | 2 of 3 inside the limit | 35 % |

In total, 33 of 45 values are inside the limits. Output high is also inside the limit in all nine cases, but this proves nothing: it equals the supply voltage.

- **The DC levels at 25 °C are correct.** All 24 levels and margins are inside the limits, for four sizes and three supply voltages.
- **The gain is too high.** The model gives up to 69 % more. The published gain grows slowly with the size of the switch, and the simulated gain grows fast. We do not know the reason. A measurement with large input steps, or a drain conductance that the model does not have, can both cause this.
- **The trend with temperature is too strong.** From 25 °C to 200 °C, the switching point moves by −0.28 V in the model, and by −0.09 V in the paper. The curves in the paper also disagree with its text here: a line through the transfer curves gives a threshold shift of −0.21 V, but the text gives −0.1 V. The model follows the curves.

## Predictions of test B

`predicted_rings.csv` and `predicted_inverter.csv` hold the predictions. We made them on 2026-12-27, before we read the figures.

| Condition | Typical | Range of the corners |
|---|---|---|
| 4 V, 25 °C | 0.174 ns | 0.119 ns to 0.309 ns |
| 5 V, 25 °C | 0.192 ns | 0.130 ns to 0.343 ns |
| 6 V, 25 °C | 0.210 ns | 0.143 ns to 0.371 ns |
| 5 V, 100 °C | 0.298 ns | 0.205 ns to 0.529 ns |
| 5 V, 150 °C | 0.384 ns | 0.268 ns to 0.676 ns |

We already knew two of the published values, so they are a check and not a blind test: 0.175 ns at 4 V, and 0.21 ns or 0.31 ns at 5 V.

These choices without data change the delay at 5 V and 25 °C:

| Choice | Delay |
|---|---|
| No wires | 0.166 ns |
| Oxides of 0.3 µm or 1 µm instead of 0.5 µm | 0.196 ns or 0.191 ns |
| Fringing capacitance of the transistors two or three times larger | 0.219 ns or 0.246 ns |
