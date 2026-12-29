# Lab D: Answers

Try the questions of [Lab D](lab_d.md) first.

## Step 1, the calculation

The current is 3.5 mW ÷ 5 V = 0.7 mA, which is 0.7 pC per ns. The time is 10 pC ÷ 0.7 pC/ns = 14 ns. The simulation gives 16 ns. The rest is the time that stage 1 needs, and the charge that the transistors of stage 2 need themselves.

## Question 1

The charge is almost the same, so the load needs 14 ns ÷ 6 = 2.4 ns. But the delay also contains the time of stage 1. It must first turn off the switch of stage 2. This switch is 16 times wider now, so its gate needs more charge, and stage 1 did not become stronger. This part is about 2 ns.

A wider driver needs a wider first stage at some point. This is why large drivers often have three or more stages, and each one is some times wider than the one before.

## Question 2

It goes into the capacitance between the gate and the drain. The drain voltage falls by 50 V, so the voltage over this capacitance changes a lot, and this needs a lot of charge. No current is left to raise the gate voltage, so the gate voltage stays flat until the drain has reached its low value.

## Question 3

A gate uses power when its output is low. When `hemt_p` is off, the output of stage 2 is low, and its wide load gives 4.2 mA from 6.5 V. This is 27 mW. When `hemt_p` is on, only the output of the small stage 1 is low, and it uses 3.5 mW.

## Question 4

The gate of `hemt_p` has a limit of 7 V, for a life of 10 years at 150 °C. Above it, the transistor wears out faster, or breaks. With a supply of 6.5 V that can be 5 % too high, the simulations of the kit reach 6.83 V. This is just below the limit.

## Step 4, the estimate

The peak is about 2.8 W high, and its foot is about 4.5 ns wide. ½ × 2.8 W × 4.5 ns = 6.3 nJ. The simulation gives 5.97 nJ, because the right side of the peak falls faster than a triangle.

## Question 5

| Load of stage 2 | Edges + driver at 1 MHz | Edges + driver at 10 MHz |
|---|---|---|
| 18 µm | 11.6 + 10.0 = **21.6 mW** | 116 + 10 = 126 mW |
| 36 µm | 7.8 + 16.7 = 24.5 mW | 78 + 17 = 95 mW |
| 72 µm | 5.8 + 30.2 = 36.0 mW | 58 + 30 = **88 mW** |

At 1 MHz, the narrow load is the best one. At 10 MHz, the wide load is the best one, but only by a little. The best size of a driver depends on the frequency.

The kit uses 36 µm. This is not the best value at 1 MHz in the typical case. It leaves room for slow chips, where the edges take more than four times longer.

## Question 6

Use a wider `hemt_p`. Its on-resistance is lower then. But a wider transistor has larger capacitances, so the edges cost more energy, and the driver must also be stronger. This is the same trade as in question 5. A wider transistor also needs thicker metal, because the thin metal of this kit already adds about 20 % to the on-resistance.

## Question 7

The capacitance between the gate and the drain. When the drain voltage rises by 50 V, a current flows through this capacitance into the gate. The switch of stage 2 must carry this current to the ground. It acts as a resistor, so the current raises the gate voltage. A wide switch has a lower resistance, so the voltage rises less.

## Question 8

No. The lowest threshold voltage is 2.3 V − 0.28 V = 2.0 V, and the typical threshold voltage is 2.3 V. The gate reaches 3.30 V on the slowest chip. Even its threshold voltage of 2.9 V is lower than that. The power transistor then turns on for a moment, although it must be off. In many power circuits, this makes a short circuit between the supply and the ground, and the large current can destroy the transistors.

The kit uses a limit of 2.5 V in this test. The driver with 288 µm stays below it in all 61 cases, with at most 2.21 V. This is a little above the lowest threshold voltage of 2.0 V. But the pulse lasts only about 1 ns, so the transistor lets through less than 2 % more charge than its capacitances alone. With 108 µm, it is up to 58 % more.

The simple test in step 5 does not show this problem, because there the driver only has to switch the transistor, and not to hold it off.

## Question 9

Switch the 5 V supply on first, and switch the 6.5 V supply off first. Without 5 V, the output of stage 1 cannot go high. Then the switch of stage 2 stays off, and the load of stage 2 pulls the gate up to 6.5 V.

A better driver would have a circuit that holds the gate low until both supplies are present.
