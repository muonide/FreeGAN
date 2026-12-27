# Lab B: Answers

Try the questions of [Lab B](lab_b.md) first.

## Step 1, the values from the plot

At an input of 3 V, the output is about 0.4 V. At 2 V, it is about 4.7 V. For the output low, any value from 0.25 V to 0.4 V is a good reading.

## Question 1

The load is always on, so a current always flows into the output. The switch must carry this current to ground. A transistor that is on acts as a resistor, and a current through a resistor needs a voltage.

## Question 2

The current is about 1.4 mA. At 5 V, this is about 7 mW. For 5,000 inverters with a low output, it is about 35 W. A small chip cannot get rid of so much heat. This is why GaN logic stays small, or uses narrower transistors.

## Question 3

The transistor curves give 0.32 V, and the measured inverter gives 0.33 V. They agree. The model gives 0.28 V. So the inverter agrees with its transistors here, and the model is the one that differs.

The model does not follow the measured curves of the switch exactly at a low VDS. The measured curve at 5 V reaches zero current at about 0.03 V, not at 0 V, and the model has no such offset. You saw this in question 4 of Lab A. The offset probably comes from the measurement, so a model without it is not simply wrong. This one explains most of the difference.

## Question 4

The transistor curves and the model both give 2.39 V, and the measured inverter gives 2.28 V. So the model follows the transistors, but the inverter behaves differently. A better fit to these curves cannot correct this.

This does not prove that a measurement is wrong. The inverter and the single transistors can be different samples. On one published sample, the threshold voltage of the switch varies with a standard deviation of 0.094 V, and the difference here is 0.11 V.

## Question 5

The speed. When the switch turns off, only the load charges the next gate and the wires. A load of half the width gives half the current, so the output rises about two times more slowly.

## Question 6

The output low depends on the ratio of the two transistors, and not on their strength. In `ss`, both are weak, so the ratio changes little. In `sf`, the ratio changes most: a strong load pushes more current through a weak switch.

## Question 7

In one period, each node goes up once and goes down once. For each of these two changes, the signal must pass all seven stages. So a period has 2 × 7 = 14 delays.

## Question 8

The 0.21 ns come from the fastest ring that the authors measured. A typical model should match a typical ring, not the best one. Another ring of the same design has 0.31 ns, and the model is 38 % too fast for it.

A better sentence: "The typical model gives 0.19 ns, and the corners give 0.13 ns to 0.34 ns. Two measured rings of this design have 0.21 ns and 0.31 ns. So the typical model is probably too fast, and two rings are too few to say by how much."

## Question 9

No, in both cases. The simulation of `wrong.cir` works, and gives an output low of 0.56 V, as in step 3. Nothing tells you that the layout is different. DRC checks only the shapes against the design rules, and a load of 12 µm breaks no rule. Only LVS compares the two circuits.
