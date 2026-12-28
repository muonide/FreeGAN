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

## Test C: flip-flop, latch, and logic gates

[sequential.md](sequential.md) has the rules and the results of a third test, for larger circuits of the FreeGaN process. It failed: only 9 of 28 values are inside the limits.

## Round 2: temperature

Tests A, B, and C showed that the cards of round 1 reacted too much to temperature. Round 2 has new cards, which use more transistor data. [temperature.md](temperature.md) has the rules and the results of test D, with inverters at 300 °C that we had not looked at. It failed: only 8 of 23 values are inside the limits. The output levels of the E/D inverter improve a lot, but the switching point and the noise margins stay wrong.

The results on the rest of this page are those of round 1. `round2/` has the same tests with the new cards, as a regression check.

## Round 3: two other processes

[open_papers.md](open_papers.md) has the rules and the results of test E. We fitted new cards to the transistors of two open papers, and predicted their inverters before we read them. It failed: only 9 of 50 values are inside the limits. The published transistor curves, without any model, also miss the published inverters, in all 20 cases that we can check.

## Test F: published gate drivers

[gate_driver.md](gate_driver.md) has the rules and the results of a test of the 100 V transistor in two published circuits. We committed the predictions before we opened the measured results. It failed: 3 of 7 values are inside the limits. For a GaN driver chip, the peak gate voltage and the turn-on time are within 5 %, but the turn-off time is too long. For a packaged transistor, 4 of 5 values are outside, mostly because of two wrong assumptions about the test board.

## Round 4: low drain voltage

The output low of the inverter was too low in test B. Part of this error came from the fit: it almost ignored the transistor curves at a low drain voltage. The new card of `hemt_e` corrects this with transistor data only. [models/fit/README.md](../models/fit/README.md#low-drain-voltage) explains it.

**This is a regression check, not a prediction.** We knew every published value of tests B, C, and D before we made this card. `round4/` has every value. Test A uses other cards, so it does not change. Test E also uses other cards.

| Test | Round 2 | Round 4 | What changes |
|---|---|---|---|
| B, ring oscillators and inverter | 11 of 13 | **10 of 13** | The output low is 0.28 V. It was 0.26 V, and the measurement gives 0.33 V, so it is still outside the limit. One ring delay at 150 °C becomes worse: it is now 0.166 ns too short, and the limit is 0.162 ns. |
| C, flip-flop, latch, and logic gates | 17 of 28 | 17 of 28 | The same values are inside. Most levels change by less than 0.01 V. |
| D, inverters at 300 °C | 8 of 23 | 8 of 23 | The same values are inside. |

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

**Correction, 2026-12-27:** the reason for the delay limit was wrong. The two published values, 0.21 ns and 0.31 ns, are for two different ring oscillators of the same design. `yuan2022ring` says this, but the thesis does not. The limit stays at 30 %, because we do not change a rule after the comparison.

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

## Results of test B

Round 1, 2026-12-27. `compare_circuits.py` compares the saved predictions with the measured points, and `results_circuits.csv` has every value. We did not change the cards, the corners, or the wires after we read the figures.

**11 of 13 values are inside the limits.** Output high is also inside, but this proves nothing.

| Quantity | Published | Predicted | Error | Inside the limit |
|---|---|---|---|---|
| Delay of the best ring, 4 V, 25 °C | 0.175 ns | 0.174 ns | −1 % | Yes |
| Delay of the best ring, 5 V, 25 °C | 0.206 ns | 0.192 ns | −7 % | Yes |
| Delay of the best ring, 6 V, 25 °C | 0.211 ns | 0.210 ns | 0 % | Yes |
| Best ring, delay at 4 V divided by delay at 5 V | 0.85 | 0.90 | +7 % | Yes |
| Best ring, delay at 6 V divided by delay at 5 V | 1.02 | 1.09 | +7 % | Yes |
| Delay of another ring, 5 V, 25 °C | 0.309 ns | 0.192 ns | −38 % | **No** |
| Delay of another ring, 5 V, 150 °C | 0.539 ns | 0.384 ns | −29 % | Yes, but close to the limit |
| Other ring, delay at 150 °C divided by delay at 25 °C | 1.75 | 2.00 | +14 % | Yes, but close to the limit |
| Inverter, output low | 0.33 V | 0.26 V | −0.07 V | **No** |
| Inverter, switching point | 2.28 V | 2.37 V | +0.09 V | Yes |
| Inverter, gain | 30 | 28 | −7 % | Yes |
| Inverter, noise margin, low | 1.51 V | 1.69 V | +0.18 V | Yes, but close to the limit |
| Inverter, noise margin, high | 2.58 V | 2.46 V | −0.12 V | Yes |

All rings have seven stages. The gain is the slope over steps of 0.05 V, for both curves.

- **The model gives the speed of the best ring, not of a usual ring.** The first three delays come from the fastest ring that the authors measured. Another ring of the same design is 50 % slower, and the model is 38 % too fast for it. A typical model must not match the best sample, so our typical delay is probably too short.
- **The published rings also drive an output buffer.** It adds a delay that our ring does not have. The authors call their values an upper limit.
- **The delay grows too fast with temperature.** From 25 °C to 150 °C, it doubles in the model and grows by 75 % in the measurement. Test A shows the same direction: the model reacts too much to temperature.
- **The output low is too low.** The published on-resistance of the switch differs between samples: 9 Ω·mm in the thesis and 12 Ω·mm in `yuan2022ring`. The model follows the first. This ratio is close to the ratio of the output levels, so it can explain the error, but we did not test it. **Correction, 2026-12-27:** it does not explain the error. The published curves of the 9 Ω·mm transistor alone give an output low of 0.32 V, so most of the error came from our fit. [Round 4](#round-4-low-drain-voltage) corrects a part of it.
- **This test is not fully blind.** We knew the delays at 4 V and 5 V before. Of the nine values that we did not know, eight are inside the limits.
- **The sample is small.** It has two rings and one inverter from one laboratory. The corners cover every delay, but they are wide: the slowest is 2.6 times the fastest.

The delays of the 5-stage rings are in `data/curves/circuit_delay.csv`. We made no prediction for them.

## Ideas for a next round

These facts came from the papers after the first comparison. They must not change round 1.

- `xie2023dtco` gives parameters of an MVSG model for the same process, with other values for the access resistance than the thesis.
- `xie2023dtco` shows a cross-section of the metals. We read about 0.4 µm to 0.5 µm of oxide, so our assumption of 0.5 µm is reasonable.
- A test ring needs the output buffer of the published circuit.
