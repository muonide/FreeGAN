# Prediction test C: flip-flop, latch, and logic gates

This test continues the [prediction test](README.md) with circuits that have more transistors. We wrote the rules on this page before the first simulation of these circuits. The Git history shows the order.

The rules 1 to 4 of the [prediction test](README.md#rules) apply. The cards and the corners are those of round 1. We do not change them.

**Later, round 2:** new cards bring 17 of 28 values inside the limits, but this is a regression check and not a prediction. [temperature.md](temperature.md) explains it. The results on this page are those of round 1.

## Published circuits

All circuits come from the FreeGaN process, and have a supply of 5 V.

| Circuit | Transistors | Source | What we use from the source for the simulation |
|---|---|---|---|
| D flip-flop | 20 | `yuan2022thesis`, Fig. 4-6 | Schematic, Fig. 3-4(c). Sizes, Section 4.3. Clock inverter and buffers, micrograph in Fig. 4-6(b) |
| D latch | 13 | `yuan2022thesis`, Fig. 4-6 | The same, with the micrograph in Fig. 4-6(a) |
| NAND and NOR | 3 each | `xie2023dtco`, Fig. 3 | Schematic, `yuan2022thesis`, Fig. 3-3 |
| Arithmetic logic unit: XOR, and A > B | Not published | `xie2023dtco`, Fig. 3 | The logic table only. We build it from inverters, NAND, and NOR. |

All switches have a width of 36 µm and all loads have 12 µm, as in Section 4.3. The clock inverter is three times larger. We read this from the micrograph. The source does not give the sizes of the NAND, the NOR, and the logic unit, so we assume the same sizes.

## What we knew before the test

We read the text of the sources before we wrote the rules, but we did not look at the figures with the measured curves.

| Quantity | What we knew |
|---|---|
| Setup time of the flip-flop | 9 ns at 25 °C, and an estimated clock of 55 MHz at 25 °C and 36 MHz at 300 °C. So we knew the ratio of the setup times between these two temperatures, 1.5. We also knew that the authors' own simulation gives a shorter time than their measurement, and that they blame the wires. |
| Output levels of the flip-flop and the latch | The swing is more than 4 V at 300 °C. |
| All levels of the NAND, the NOR, and the logic unit | Nothing |

## What we predict

| Quantity | Condition | Limit | Reason |
|---|---|---|---|
| Setup time | 25 °C | 30 % | The limit of the delays in round 1 |
| Setup time divided by its value at 25 °C | Each measured temperature up to 300 °C | 15 % | The limit of the ratios in round 1 |
| Output low of each output | 300 °C | 0.1 V | We read a waveform with a scale of 5 V, so 0.05 V as in round 1 is too small |
| Output high of each output | 300 °C | 0.25 V | 5 % of the supply |

- **The setup time** is the shortest time from the rising edge of D to the rising edge of CLK for which Q still goes to 1. Both edges count at 2.5 V, and take 1 ns from 0 V to 5 V.
- **The wires** come from a FreeGaN layout. The published layout is larger, and has pads.
- **300 °C is outside the range of the kit.** The specification ends at 150 °C. We make the prediction anyway, because the published levels exist only there. The results at 150 °C and below count more.

We expect that the setup time at 25 °C fails. Four gate delays of 0.2 ns are much less than 9 ns.

## Results

Round 1, 2026-12-27. `compare_sequential.py` compares the saved predictions with the measured points, and `results_sequential.csv` has every value. We did not change the cards, the corners, or the wires after we read the figures.

**The test failed. Only 9 of 28 values are inside the limits.** Eight of these nine are an output high, which proves little, because it is close to the supply voltage. All 20 logic states are correct.

| Quantity | Inside the limit |
|---|---|
| Setup time at 25 °C | 0 of 2 |
| Setup time divided by its value at 25 °C | 0 of 6 |
| Output low at 300 °C | 1 of 11 |
| Output high at 300 °C | 8 of 9 |

### Setup time

The two sources measured two samples of the flip-flop, and their results differ by a factor of 2.3.

| Quantity | `yuan2022thesis`, Fig. 4-6(e) | `xie2023dtco`, Fig. 5(d) | Predicted |
|---|---|---|---|
| 25 °C | 9 ns | 21 ns | 1.05 ns |
| 100 °C divided by 25 °C | 1.11 | 1.09 | 1.36 |
| 200 °C divided by 25 °C | 1.33 | 1.14 | 1.85 |
| 300 °C divided by 25 °C | 1.56 | 1.33 | 2.23 |

- **The measured times are probably not the times of the transistors.** Our model gives the delay of the published rings within 38 %, but the flip-flop is 9 to 20 times slower than the prediction. The simulation of the authors gives about 2 ns, so it is also much too short. The thesis blames the wires. The pads and the test setup can also add time. We cannot separate these causes.
- **The ratios then prove little.** A fixed delay from the wires or the test setup makes the measured ratio smaller. But the error has the same direction as in tests A and B, so a part of it is probably in the model.

### Output levels at 300 °C

| Output | Published | Predicted |
|---|---|---|
| NOR, one input high | 0.27 V and 0.29 V | 0.65 V |
| NOR, both inputs high | 0.20 V | 0.40 V |
| NAND, both inputs high | 0.42 V | 1.45 V |
| XOR, output low | 0.32 V and 0.34 V | 0.64 V |
| A > B, output low | 0.24 V to 0.32 V | 0.39 V to 0.65 V |
| A > B, output high | 5.0 V | 4.68 V |
| Latch, stored 0 | 0.76 V | 0.64 V |
| Flip-flop, stored 0 | 0.66 V | 0.65 V |

- **The model reacts too much to temperature.** At 300 °C, the published NOR has about the same output low as the published inverter at 25 °C, 0.33 V. In the model, the output low grows from 0.26 V to 0.65 V.
- **The error of the NAND is the largest, because its two switches are in series.** The source does not give its sizes. We assumed 36 µm. Wider switches in the published NAND would explain a part of the error.
- **The one level that passes is probably luck.** When the clock is low, the measured output low of the latch and the flip-flop is only about 0.2 V to 0.3 V. We think that a voltage drop in a shared ground line causes the higher level when the clock is high. Our prediction has no such line.
- **The published sizes have little margin.** In the corner `sf`, with a weak switch and a strong load, the predicted flip-flop does not work at 300 °C.

### What we learn

1. The kit is not valid at 300 °C. The specification stops at 150 °C, and this test shows that the limit is necessary.
2. All three tests show the same error: the model gets worse too fast with temperature. The next round must start there. The temperature coefficients come from one e-mode device (`yuan2022_e2`) and one d-mode device from another laboratory (`huang2018_d`).
3. The setup time of these flip-flops is not a good check of a transistor model. The delays of ring oscillators are better.
4. The logic levels of NAND and NOR at 25 °C to 150 °C would be a better test, but we found no published values.
