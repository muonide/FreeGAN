# Lab C: Answers

Try the questions of [Lab C](lab_c.md) first.

## Question 1

Each switch that is on acts as a resistor. Two equal resistors in parallel have half the resistance. The current of the load stays almost the same, so the voltage is also half as large.

## Question 2

The load sets the current, and the switches only share it. The load is a transistor with its gate connected to its source. It gives an almost constant current of about 0.7 mA, and 5 V × 0.7 mA = 3.5 mW.

## Step 2, the prediction

Two resistors in series have twice the resistance, so the prediction is 2 × 0.28 V = 0.56 V. The simulation gives 0.58 V. The upper switch is a little weaker, because its source is not at 0 V. See question 3.

## Question 3

The source of the lower switch is at 0 V. The source of the upper switch is at the voltage between the two switches, which is about half of the output low. So the upper switch gets less voltage between its gate and its source, and it needs a higher input voltage to pull the output low.

## Step 4, the width

Each switch needs twice the width, 36 µm. Then each one has half the resistance, and two of them in series have the resistance of one normal switch. In this corner, the inverter and the NAND gate with 36 µm both have an output low of 0.70 V.

## Question 4

The load of a gate charges the gates of the next switches. A wider switch has a wider gate, and so a larger capacitance. The load still has a width of 6 µm and the same current. So it needs more time.

## Question 5

- Against 18 µm: in the worst corner, the output low is 1.50 V, and the smallest noise margin is only 0.77 V.
- Against 54 µm: the ring is about 30 % slower, and the gate needs more area. The noise margins with 36 µm are already larger than 1.5 V in this corner.

The NAND gate with 36 µm already has an area of 1837 µm². The NOR gate has 1106 µm².

## Question 6

Input b, for the switch next to the output. When the lower switch turns off, the load must charge the output, and also the net between the two switches through the upper switch. When the upper switch turns off, it separates this net from the output, so there is less to charge.

But input b also has the smaller margin for a high input. A better speed often has a price.

## Question 7

72 × 2.6 mW = 190 mW. A simulation of the adder gives about 180 mW, so this simple estimate is good.

For comparison: a phone processor has billions of transistors. With this logic, it would need far too much power. This logic is useful for small circuits next to a power transistor, as in Lab E.

## Question 8

- **Speed and area.** The NAND gate is slower than the NOR gate, and larger.
- **The table is not the circuit.** The power depends on how often each output is low in the real circuit. If you replace NOR gates with NAND gates, you also need other gates, and the inputs change.

## Step 6, the half adder

```spice
Xco na nb co vdd gnd sub nor2_x1
Xs none co s vdd gnd sub nor2_x1
```

- `co` is high if neither `na` nor `nb` is high. Then `a` and `b` are both high.
- `s` must be low in two cases. If no input is high, `none` is high. If both inputs are high, `co` is high. So `s` is high if neither `none` nor `co` is high.

The two inputs of a NOR gate can change places.

| a | b | Low outputs | Count × 3.5 mW | Simulation |
|---|---|---|---|---|
| 0 | 0 | `co` and `s` | 7.0 mW | 8.0 mW |
| 0 | 1 | `nb`, `none`, and `co` | 10.5 mW | 10.9 mW |
| 1 | 0 | `na`, `none`, and `co` | 10.5 mW | 10.9 mW |
| 1 | 1 | `na`, `nb`, `none`, and `s` | 14.0 mW | 14.4 mW |

## Question 9

The gate of a GaN e-mode transistor is not perfectly insulated. At 5 V, a small current flows into it, here about 0.07 mA. The load of the gate before it must supply this current. This costs a little power, and the voltage over the load is 0.06 V. In a silicon CMOS circuit, this current is almost zero.

In each row, count the high outputs that drive another gate. In the first row there are three, `na`, `nb`, and `none`, so the difference is larger there.

**Be careful with this number.** At 5 V, the model has about two times more gate current than the published transistor: 3.4 mA/mm, and not 1.5 mA/mm. The effect is real, but the model makes it too large.
