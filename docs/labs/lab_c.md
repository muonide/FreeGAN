# Lab C: NAND and NOR gates

In [Lab B](lab_b.md), you studied an inverter: one switch and one load. In this lab, you add a second switch. There are two ways to do this, and one of them causes trouble. At the end, you connect five gates to a circuit that adds two bits.

**Time:** about 60 to 90 minutes. This is an estimate, because no student has tested the lab yet. No command takes more than a few seconds.

## Goals

After this lab you can:

- explain how two switches make a NOR gate or a NAND gate.
- predict the output low of both gates from the inverter.
- choose the width of switches in series, and check your choice in a bad corner.
- say when a gate uses power, and estimate the power of a circuit by counting.
- write a small netlist from standard cells.

## What you need

- Labs A and B.
- The tool container and the compiled model. Do steps 1 and 2 of the [quick start](../../README.md#quick-start).

Run each command in the container, from the top of the repository. Open the plots in `build/lab_c/` on your own computer. Each command replaces its last plot.

## Background

A logic gate has inputs and an output, and each one is low (0) or high (1). Here, 0 is a voltage near 0 V, and 1 is a voltage near 5 V.

| a | b | NOR: high if no input is high | NAND: low only if both inputs are high |
|---|---|---|---|
| 0 | 0 | 1 | 1 |
| 0 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 |
| 1 | 1 | 0 | 0 |

Both gates start from the inverter of Lab B:

![Circuits of the NOR gate and the NAND gate](gates.svg)

- **NOR:** the two switches are in parallel. Each one alone can pull the output low.
- **NAND:** the two switches are in series. The current must go through both, so both must be on.

The load at the top is always on, as in Lab B. These gates have half the size of the inverter in Lab B: the load has a width of 6 µm, and a normal switch has 18 µm. The ratio is 3 to 1 again.

## Step 1: The NOR gate

An inverter of this size has an output low of 0.28 V, and it then uses 3.5 mW.

**Before you run the command,** write down your prediction for the NOR gate. What is the output voltage if one input is high? What is it if both inputs are high?

```bash
examples/lab_c/lab_c.py table nor2_x1
```

```text
  a  b        y     power
  0  0     5.00 V      0.0 mW
  0  1     0.28 V      3.5 mW
  1  0     0.28 V      3.5 mW
  1  1     0.14 V      3.5 mW
Average power 2.6 mW
```

The average gives each of the four rows the same weight.

**Question 1.** Why is the output low with two high inputs half of the output low with one high input?

**Question 2.** With two high inputs, two switches carry current. Why is the power still 3.5 mW?

## Step 2: The NAND gate

Now put the switches in series. Start with the same width for each switch, 18 µm.

**Before you run the command,** predict the output low of the NAND gate. When a switch is on, treat it as a resistor.

```bash
examples/lab_c/lab_c.py table nand2_x1 --switch 18
```

```text
  a  b        y     power
  0  0     5.00 V      0.0 mW
  0  1     5.00 V      0.0 mW
  1  0     5.00 V      0.0 mW
  1  1     0.58 V      3.5 mW
Average power 0.9 mW
```

An output low of 0.58 V is not good, but the next gate still sees a low input. So is this gate good enough?

## Step 3: The bad chip again

In Lab B, the corner `sf` was the worst one for the output low: a weak switch and a strong load. Test the NAND gate in this corner, on a hot chip:

```bash
examples/lab_c/lab_c.py margins nand2_x1 --switch 18 --corner sf --temp 150
```

```text
Input that changes         a       b
Output low              1.50    1.50 V
Switching point         3.32    3.81 V
Noise margin, low       1.27    2.07 V
Noise margin, high      1.40    0.77 V
```

![Transfer curves of the NAND gate in the corner sf at 150 °C](nand_margins.png)

The command sweeps one input, while the other input stays high. It does this for each input. In the circuit above, input a controls the lower switch, and input b controls the upper switch.

The output low is now 1.50 V. The noise margins also shrink. The smallest one is 0.77 V: if a high input b falls from 5 V to less than 4.23 V, the output is no longer clearly low.

**Question 3.** Input b has a smaller margin for a high input than input a. Why? Hint: a switch turns on because of the voltage between its gate and its source. What is the voltage at the source of the upper switch?

## Step 4: Wider switches

You can correct the NAND gate with wider switches. **Before you continue,** decide: which width gives the NAND gate the same output low as the inverter? Then test two widths in the same corner:

```bash
examples/lab_c/lab_c.py margins nand2_x1 --switch 36 --corner sf --temp 150
```

```text
Input that changes         a       b
Output low              0.70    0.70 V
Noise margin, low       1.57    1.82 V
Noise margin, high      2.00    1.69 V
```

```bash
examples/lab_c/lab_c.py margins nand2_x1 --switch 54 --corner sf --temp 150
```

```text
Output low              0.47    0.47 V
```

So 54 µm is even better. Why not use it? Measure the speed. The next command connects seven equal gates in a ring, as in Lab B:

```bash
examples/lab_c/lab_c.py ring nor2_x1
```

```text
Delay of one gate  0.176 ns
```

```bash
examples/lab_c/lab_c.py ring nand2_x1 --switch 18
```

```text
Delay of one gate  0.377 ns
```

```bash
examples/lab_c/lab_c.py ring nand2_x1 --switch 36
```

```text
Delay of one gate  0.602 ns
```

```bash
examples/lab_c/lab_c.py ring nand2_x1 --switch 54
```

```text
Delay of one gate  0.793 ns
```

These rings have no wires, so a real ring is slower.

**Question 4.** Wider switches carry more current. Why do they make the ring slower? Hint: what must the load of a gate charge?

**Question 5.** The kit uses 36 µm. Give one reason against 18 µm, and one reason against 54 µm.

The ring uses input a, and the other input stays high. Now use input b:

```bash
examples/lab_c/lab_c.py ring nand2_x1 --switch 36 --input b
```

```text
Delay of one gate  0.257 ns
```

**Question 6.** In your circuit, one signal always arrives later than the others. Which input of a NAND gate do you give it?

## Step 5: Count the power

In steps 1 and 2, you saw a simple rule: **a gate uses 3.5 mW when its output is low, and almost nothing when its output is high.**

| Gate | Low outputs in the table | Average power |
|---|---|---|
| NOR | 3 of 4 | 2.6 mW |
| NAND | 1 of 4 | 0.9 mW |

In CMOS logic, a gate uses power mostly when it switches. Here, a gate uses power even when nothing happens.

**Question 7.** [The 8-bit adder](../../examples/adder/README.md) of the kit has 72 NOR gates. Assume that each row of the table is equally probable. Estimate the power of the adder.

**Question 8.** A classmate says: "The NAND gate uses less power, so we should always use it." What speaks against this?

## Step 6: Your own circuit

A half adder adds two bits. Its output `s` is the sum, and its output `co` is the carry:

| a | b | co | s |
|---|---|---|---|
| 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | 0 |

You can make it from two inverters and three NOR gates. Copy the template:

```bash
cp examples/lab_c/half_adder.cir build/lab_c/half_adder.cir
```

Open `build/lab_c/half_adder.cir` in a text editor on your own computer. A line that starts with `*` is a comment. Each other line in the middle places one gate:

```spice
Xnone a b none vdd gnd sub nor2_x1
```

| Part of the line | Meaning |
|---|---|
| `Xnone` | The name of this gate. It must start with `X`. |
| `a b none` | The nets at its two inputs and its output. A net is a wire with a name. All pins with the same net name are connected. |
| `vdd gnd sub` | The supply, the ground, and the silicon substrate. They are the same for each gate. |
| `nor2_x1` | The type of the gate |

Two lines are not complete. **Replace each `???` with the name of a net,** and save the file. These hints help:

- `na` is the opposite of `a`, and `nb` is the opposite of `b`.
- A NOR gate is high if none of its inputs is high. When do you want `co` to be high? Say it as "`co` is high if neither ... nor ... is high."
- Do the same for `s`. It must be low in two rows of the table. Which net is high in the first of these rows, and which net is high in the second one?

<!-- The test of the labs does this step for the student:
```bash
cp examples/lab_c/half_adder_answer.cir build/lab_c/half_adder.cir
```
-->

**Before you simulate,** count the low outputs of the five gates in each row of the table, and predict the power.

```bash
examples/lab_c/lab_c.py table half_adder --netlist build/lab_c/half_adder.cir
```

```text
  a  b        s         co     power
  0  0     0.28 V     0.14 V      8.0 mW
  0  1     5.00 V     0.28 V     10.9 mW
  1  0     5.00 V     0.28 V     10.9 mW
  1  1     0.28 V     4.94 V     14.4 mW
```

If your voltages are different, compare your table with the one above, find the first wrong row, and follow the nets of this row through the gates. If you do not find the mistake, look at `examples/lab_c/half_adder_answer.cir`.

**Question 9.** Your count gives a little less power than the simulation. And why is `co` in the last row 4.94 V, and not 5.00 V? Hint: `co` is the only output that drives another gate.

## What you learned

- Switches in parallel make a NOR gate, and switches in series make a NAND gate.
- Switches in series add their voltages. They must be wider, and this costs area and speed.
- A gate that works in the typical case can still fail on a bad chip. Always check the worst corner.
- In this logic, each low output costs power all the time. You can estimate the power by counting.

Compare your answers with [the answers](lab_c_answers.md). Then continue with [Lab D](lab_d.md), where a logic signal switches 50 V.
