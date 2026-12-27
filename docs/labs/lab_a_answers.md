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

The on-resistance is a slope. With 7.2 Ω·mm, a current of 0.1 V ÷ 7.2 Ω·mm = 14 mA/mm would flow at 0.1 V. The measured current is only 10 mA/mm, so the measured line does not go through zero. It reaches zero current at about 0.03 V. The model has no such offset.

The offset probably comes from the measurement. The published curves at 4 V, 4.5 V, and 5 V even cross below 0.3 V, so that a higher gate voltage gives less current. A slope hides an offset like this, so also look at the points.

## Question 5

The change adds 2 × 0.46 = 0.92 Ω·mm, so the prediction is 7.0 + 0.9 = 7.9 Ω·mm. The simulation also gives 7.9 Ω·mm.

The total error rises from 1.6 % to 4.4 %, because the contacts carry the current at every voltage. A change of one parameter affects the complete curve, not only the on-resistance.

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
