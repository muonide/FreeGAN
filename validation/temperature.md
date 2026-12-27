# Prediction test D: inverters at high temperature

Tests A, B, and C show one common error: the model gets worse too fast with temperature. Round 2 corrects the temperature behavior of `hemt_e` and `hemt_d`, and test D checks the corrected cards with circuits that nobody in this project has compared with a model.

We wrote the rules on this page before we changed a card, and before we looked at the figures of test D. The Git history shows the order.

## Rules for the new cards

1. Each change needs evidence from a single transistor, or a physical law with a source. A result of a circuit is never a reason for a value.
2. Tests A, B, and C are not blind anymore. We know their results, and they are the reason for round 2. They are now regression checks: we run them after the cards are final, we report them with this label, and we do not change the cards after we see them.
3. We commit the cards first. Then we commit the predictions. Then we read the figures of test D.
4. If the new cards fail, the result stays in the repository. A later change starts round 3 and needs other circuits.

## Circuits that we held back

All circuits come from the FreeGaN process. The switch is 36/2 µm, and the load is 12/2 µm.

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
