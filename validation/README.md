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
| Ring oscillators of `yuan2022thesis` at 5 V and 25 °C | We knew both published delays, 0.21 ns and 0.31 ns, and that an early card gave 0.17 ns without wires. |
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
