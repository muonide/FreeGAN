# Lab A: Answers

Try the questions of [Lab A](lab_a.md) first.

## Question 1

At 1.4 V, the measured current is about 0.09 mA/mm. A constant-current definition at this value gives 1.4 V. This does not prove that the thesis used this definition.

## Question 2

You must know the definition of the threshold voltage, VDS, the temperature, and the sweep. For the device in this lab, two definitions differ by 0.5 V. This is more than the difference between the two papers. The best comparison applies one definition to the curves of both papers.

## Question 3

| Part | Value | Share |
|---|---|---|
| Two ohmic contacts | 0.92 Ω·mm | 13 % |
| 2DEG beside the gate | 1.84 Ω·mm | 26 % |
| Channel under the gate | 7.2 − 0.92 − 1.84 = 4.4 Ω·mm | 62 % |

The shares do not add up to exactly 100 %, because they are rounded.

The channel is the largest part. It is 2 µm long, so its sheet resistance is about 2200 Ω/sq. This is much higher than the 460 Ω/sq beside the gate, because the p-type GaN layer leaves fewer electrons under the gate.

## Question 4

The RMS error covers all the points of all eight curves, and compares them with the largest current. Most points are in saturation, where the model fits well. The on-resistance uses only a few points of one curve, at a low VDS. An error of about 7 % in this slope adds little to the total.

## Question 5

The change adds 2 × 0.46 = 0.92 Ω·mm, so the prediction is 6.7 + 0.9 = 7.6 Ω·mm. The simulation also gives 7.6 Ω·mm.

This value is closer to the measured 7.2 Ω·mm than the original card, but the total error rises from 1.2 % to 4.0 %. A better value for one result can make the complete fit worse.

## Question 6

For the d-mode device, the steepest line minus half of VDS gives −1.04 V, which is nearest to −1 V. The constant current of 1 mA/mm gives −0.95 V, which is almost as near.

For the e-mode device, these methods give 1.53 V and 1.60 V, not 1.4 V. No single method in this lab gives both values of the thesis.

## Question 7

The gate connects to the source, so VGS is 0 V. The current is almost constant above a VDS of about 1.4 V. A simple rule predicts a value near this: a transistor saturates when VDS is larger than VGS − Vth, which is 0 − (−1) = 1 V. The rule ignores the voltage drop over the contacts and the 2DEG beside the gate, and the change to saturation is gradual.

## Question 8

Some possible answers:

- Any result at −40 °C, because no data below 25 °C exist.
- The off current at a high temperature, because the model has too much gate current, and that hides the off current.
- The delay of a circuit, because the capacitances are not measured.
- Any result for another gate length or spacing, because the fit has only one size.
