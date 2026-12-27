# Prediction test C: flip-flop, latch, and logic gates

This test continues the [prediction test](README.md) with circuits that have more transistors. We wrote the rules on this page before the first simulation of these circuits. The Git history shows the order.

The rules 1 to 4 of the [prediction test](README.md#rules) apply. The cards and the corners are those of round 1. We do not change them.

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
