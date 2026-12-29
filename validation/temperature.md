# Prediction test D: inverters at high temperature

Tests A, B, and C show one common error: the model gets worse too fast with temperature. Round 2 corrects the temperature behavior of `hemt_e` and `hemt_d`, and test D checks the corrected cards with circuits that nobody in this project has compared with a model.

We wrote the rules on this page before we changed a card, and before we looked at the figures of test D. The Git history shows the order.

## Rules for the new cards

1. Each change needs evidence from a single transistor, or a physical law with a source. A result of a circuit is never a reason for a value.
2. Tests A, B, and C are not blind anymore. We know their results, and they are the reason for round 2. They are now regression checks: we run them after the cards are final, we report them with this label, and we do not change the cards after we see them.
3. We commit the cards first. Then we commit the predictions. Then we read the figures of test D.
4. If the new cards fail, the result stays in the repository. A later change starts round 3 and needs other circuits.

## Circuits that we held back

All circuits come from the FreeGAN process. The switch is 36/2 µm, and the load is 12/2 µm.

| Figure in `yuan2022thesis` | Content |
|---|---|
| 4-2(a) | Transfer curves at 300 °C of an E/D inverter (d-mode load, gate tied to source) and of an E/E inverter (e-mode load, gate tied to drain) |
| 4-2(b) | Output swing of both inverters against the supply voltage at 300 °C |
| 4-2(c) | Noise margins of both inverters against the supply voltage at 300 °C |
| 4-2(d) | Transfer curves of the E/D inverter from room temperature up to 500 °C |

The transfer curve at 500 °C in Fig. 3-7 can be the same measurement as in Fig. 4-2(d), so we do not count it.

## What we knew before the test

- We read only the captions, with their voltages hidden. So we know the topics, the sizes, and the largest temperature. We do not know the other temperatures or the supply voltages. The predictions therefore cover a grid.
- **We saw three values by accident.** After we wrote these rules, a text search for section numbers printed one line of the caption of Fig. 4-2(a). At 300 °C, the E/D inverter has its largest gain at an input of 2.1 V. The E/E inverter has a largest gain of 2.7 at an input of 2.6 V. So the switching points of both inverters and the gain of the E/E inverter at 300 °C and the supply voltage of that figure are not blind. We report them, but we do not count them. We had not changed a card or made a prediction at that time.
- An earlier session of this project read the text of the thesis, which can name some gains. It did not record a value from Fig. 4-2 in the repository.
- **One value is not blind.** Test C showed the output low of a NOR at 300 °C and 5 V with one input high, 0.27 V and 0.29 V. That circuit is an E/D inverter with probably the same sizes. We report the output low and the swing of the E/D inverter at 300 °C and 5 V, but we do not count them.
- The transistor data and these circuits come from one laboratory, so this is a test of the prediction from transistor to circuit. It is not a test with another process.

## Limits

They are the limits of round 1, where they exist.

| Quantity | Limit |
|---|---|
| Output low | 0.05 V |
| Switching point, noise margins | 0.19 V |
| Gain | 30 % |
| Output swing | 0.1 V, because it contains two readings |

- Output high does not count, because it is close to the supply voltage.
- If Fig. 4-2(c) and Fig. 4-2(a) give the noise margin for the same condition, we count it once.
- Values from 25 °C to 300 °C count. Values above 300 °C appear in a separate table, because they are far outside the range of the kit.
- **The test passes if at least 80 % of the values that count are inside their limits.**

We also run the cards of round 1 on the same circuits. The new cards must do better than the old ones. If they do not, the correction has no value, even if the test passes.

## Results

Round 2, 2026-12-27. `compare_temperature.py` compares the saved predictions with the measured points, and `results_temperature.csv` has every value. We did not change a card after we read the figures.

**The test failed. Only 8 of 23 values are inside the limits, and it needs 19.** The cards of round 1 get 7 of 23 on the same circuits, so the count is almost the same. The figure has 300 °C, 400 °C, and 500 °C, and 25 °C, which test B already used. All values that count are at 300 °C.

| Quantity at 300 °C | Inside the limit, round 1 | RMS error, round 1 | Inside the limit, round 2 | RMS error, round 2 |
|---|---|---|---|---|
| E/D inverter, output low | 0 of 2 | 0.42 V | 1 of 2 | 0.07 V |
| E/D inverter, output swing | 0 of 2 | 0.42 V | 2 of 2 | 0.07 V |
| E/D inverter, noise margin, low | 0 of 3 | 0.54 V | 0 of 3 | 0.49 V |
| E/D inverter, noise margin, high | 0 of 3 | 0.95 V | 0 of 3 | 0.60 V |
| E/D inverter, gain | 1 of 1 | 16 % | 1 of 1 | 10 % |
| E/E inverter, output low | 0 of 3 | 0.17 V | 0 of 3 | 0.31 V |
| E/E inverter, output swing | 0 of 3 | 0.31 V | 0 of 3 | 0.73 V |
| E/E inverter, noise margin, low | 3 of 3 | 0.08 V | 3 of 3 | 0.04 V |
| E/E inverter, noise margin, high | 3 of 3 | 0.13 V | 1 of 3 | 0.36 V |

- **The inverter type of the kit improves in every quantity.** The E/D inverter, with a d-mode load, has 4 of 11 values inside the limits, and had 1 of 11. The errors of its output low and its swing are six times smaller.
- **Its switching point is still wrong.** At 5 V, the model gives 2.51 V, and the figure shows 2.13 V. This one error also puts both noise margins outside the limits.
- **The E/E inverter gets worse.** Its load turns off slowly near the threshold voltage, and the output high depends on this. The model gives 4.5 V, and the measurement gives 3.95 V. FreeGAN has no cell of this type.

The values that we knew before the test do not count. For the E/D inverter at 5 V, the output low is 0.32 V in the model and 0.28 V in the measurement.

### Why the switching point fails

We checked if the error comes from the model or from the data. The switching point needs no model: it is the voltage where the published current of the switch, at VGS = VDS, equals the published current of the load.

| E/D inverter, 5 V | 25 °C | 300 °C |
|---|---|---|
| From the published transistor curves only, without a model | 2.34 V | 2.53 V |
| From the new cards | 2.39 V | 2.51 V |
| Published inverter | 2.28 V | 2.13 V |

**The cards agree with the published transistors, but the published inverter does not.** At 300 °C, the difference is 0.4 V. That is about four standard deviations of the threshold voltage on the published wafer. The inverter can be another sample, or its threshold voltage can move during the measurement at a high temperature. The sources do not say which. No fit to these transistor curves can correct this error.

### Above 300 °C

These values do not count. The E/D inverter has a supply of 5 V.

| Quantity | 400 °C, published | 400 °C, round 2 | 500 °C, published | 500 °C, round 2 |
|---|---|---|---|---|
| Output low | 0.36 V | 0.35 V | 0.94 V | 0.38 V |
| Switching point | 2.18 V | 2.54 V | 2.51 V | 2.58 V |
| Gain | 17 | 27 | 4.9 | 26 |
| Noise margin, low | 1.33 V | 1.74 V | 0.59 V | 1.75 V |
| Noise margin, high | 2.54 V | 2.24 V | 2.11 V | 2.20 V |

At 500 °C, the measured gain falls strongly. Leakage of the transistors can cause this, and the model does not have it.

## Tests A, B, and C again

**These are regression checks, not predictions.** We knew the published values before we made the new cards. `round2/` has every value. The results of round 1 stay in [README.md](README.md) and [sequential.md](sequential.md).

| Test | Round 1 | Round 2 | What changes |
|---|---|---|---|
| A, `jia2021inverter` | 33 of 45 | 33 of 45 | Almost nothing. These cards already used the temperature data of their own transistors. |
| B, ring oscillators and inverter | 11 of 13 | 11 of 13 | From 25 °C to 150 °C, the delay grows by 96 %. It was 100 %, and the measurement gives 75 %. |
| C, flip-flop, latch, and logic gates | 9 of 28 | 17 of 28 | Output low: 8 of 11 inside the limit, and it was 1 of 11. The setup time still fails, and its ratio at 300 °C grows from 2.2 to 3.1, against 1.3 to 1.6. |

Tests A and B do not count the output high, as in round 1.

- **The output levels at 300 °C are much better.** The NOR gives 0.32 V, and the measurement gives 0.27 V and 0.29 V. The old cards gave 0.65 V.
- **The delay still grows too fast.** The new cards change this only a little. The ring oscillators and the transistors are different samples.

## What we learn

1. The old error had a physical cause, and we found it in transistor data. [models/fit/README.md](../models/fit/README.md#temperature) explains it.
2. The new cards describe the transistors from 25 °C to 300 °C. They predict the output levels of circuits with a d-mode load. **They do not predict the switching point or the noise margins at 300 °C.**
3. The published inverters and the published transistors of this process disagree at 300 °C. A better test needs a source that measures the transistors and the circuits on the same chip.
4. Fig. 4-2 is not blind anymore. A third round needs other circuits.
