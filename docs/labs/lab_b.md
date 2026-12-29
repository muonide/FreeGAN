# Lab B: Inverter and ring oscillator

In [Lab A](lab_a.md), you studied one transistor. In this lab, you put two transistors together and make a logic gate. Then you connect seven gates in a ring and measure their speed.

**Time:** about 60 to 90 minutes. This is an estimate, because no student has tested the lab yet.

## Goals

After this lab you can:

- predict the output levels of an inverter from transistor curves, with a ruler.
- extract the switching point, the gain, and the noise margins from a transfer curve.
- choose the width of a load, and explain what you gain and lose.
- measure the delay of a gate with a ring oscillator, and find the part that comes from the wires.
- decide if an error comes from the model or from the data.
- use LVS to find a difference between a layout and its schematic.

## What you need

- Lab A.
- The tool container and the compiled model. Do steps 1 and 2 of the [quick start](../../README.md#quick-start).

Run each command in the container, from the top of the repository. Open the plots in `build/lab_b/` on your own computer. Each command replaces its last plot.

## Background

A silicon chip has two kinds of transistors, NMOS and PMOS. In a CMOS inverter, one of them is always off, so almost no current flows when nothing changes. GaN has no good PMOS partner. FreeGAN uses two n-type transistors instead:

| Transistor | Job | Width |
|---|---|---|
| `hemt_e` | The switch. It is on when the input is high. | 36 µm |
| `hemt_d` | The load. Its gate connects to its source, so VGS is 0 V, and it is always on. | 12 µm |

When the input is high, both transistors are on. The switch pulls the output down, and the load pulls it up. The switch must win.

The measured curves come from the same public thesis as in Lab A, `yuan2022thesis`. It has the two transistors, and also an inverter and ring oscillators of these sizes. The model fit used only the transistors.

## Step 1: Load line

The same current flows through the load and the switch, because the output drives nothing else. So you can find the output voltage without a simulator.

```bash
examples/lab_b/lab_b.py loadline
```

Open `build/lab_b/loadline.png`, but **do not read the numbers in the terminal yet.**

![Load line of the inverter](loadline.png)

The blue lines are the measured current of the switch, one for each input voltage. The red line is the measured current of the load. The load gets the rest of the supply: at an output of 1 V, its VDS is 4 V. The output settles where a blue line crosses the red line.

**Before you continue:** find the output voltage for an input of 3 V, and for an input of 2 V. Then find the output low, for an input of 5 V. The line for 5 V has no label, because it leaves the plot. It is the steepest one. Write the three values down.

Now read the terminal:

```text
Output low          0.32 V
Switching point     2.39 V
```

The switching point is the input voltage that gives the same output voltage.

**Question 1.** Why can the output low never be exactly 0 V in this circuit?

**Question 2.** Read the current at the crossing point for an input of 5 V. How much power does the inverter use when its output is low? How much would a chip with 10,000 of these inverters use, if half of them have a low output?

## Step 2: Transfer curve

Now simulate the inverter with the model, and compare it with the measured inverter:

```bash
examples/lab_b/lab_b.py inverter
```

```text
                       paper   model
Output high             5.00    5.00 V
Output low              0.33    0.28 V
Switching point         2.28    2.39 V
Gain                      30      29
Noise margin, low       1.51    1.67 V
Noise margin, high      2.58    2.45 V
```

![Transfer curve of the inverter](inverter_transfer.png)

| Quantity | Meaning |
|---|---|
| Gain | The steepest slope of the curve |
| Noise margin, low | How much noise a low input can have before the output is not clearly high |
| Noise margin, high | The same for a high input |

The noise margins use the two points where the slope is −1. Between them, the inverter makes noise larger.

**Question 3.** You now have three values for the output low: from the transistor curves (step 1), from the model, and from the measured inverter. Which two agree? What does this say about the model?

**Question 4.** Do the same for the switching point. Which two agree now? Can a better fit of the model to the transistor curves correct this error?

## Step 3: Width of the load

The width of the load is your choice. **Before you run the commands,** write down your prediction for a load of 6 µm and for one of 24 µm. Does the output low rise or fall? Does the switching point rise or fall?

```bash
examples/lab_b/lab_b.py inverter --load 6
```

```text
                       model
Output low              0.14 V
Switching point         2.11 V
Noise margin, low       1.57 V
Noise margin, high      2.75 V
```

```bash
examples/lab_b/lab_b.py inverter --load 24
```

```text
                       model
Output low              0.56 V
Switching point         2.84 V
Noise margin, low       1.90 V
Noise margin, high      1.95 V
```

There is no `paper` column, because nobody published these sizes.

**Question 5.** A load of 6 µm gives a better output low and uses less power. What gets worse? Think about what the load must do when the output goes from low to high.

## Step 4: A bad chip

No two chips are equal. A corner is a pair of models for an extreme chip. In the corner `sf`, the switch is weak and the load is strong:

```bash
examples/lab_b/lab_b.py inverter --corner sf
```

```text
                       paper   model
Output low              0.33    0.64 V
Switching point         2.28    3.21 V
Noise margin, low       1.51    2.03 V
Noise margin, high      2.58    1.57 V
```

**Question 6.** Why is `sf` the worst corner for the output low, and not `ss`, where both transistors are weak?

## Step 5: Ring oscillator

A gate switches in less than a nanosecond, which is hard to measure. A ring oscillator solves this. Seven inverters in a ring can never settle, so the signal runs around the ring again and again. One period is long enough to measure.

```bash
examples/lab_b/lab_b.py ring
```

```text
Period              2.67 ns
Delay of one stage  0.191 ns
```

Open `build/lab_b/ring.png`. It shows two neighbors in the ring.

**Question 7.** The script divides the period by 14 to get the delay of one stage. Why 14, and not 7?

This simulation includes the capacitance of the wires, from the layout of the ring. Take it away:

```bash
examples/lab_b/lab_b.py ring --wires no
```

```text
Period              2.31 ns
Delay of one stage  0.165 ns
```

So the wires make the ring about 16 % slower, although they are short.

## Step 6: What would you report?

The authors of the thesis measured two rings of the same design, each at 5 V and 25 °C:

| Ring | Delay of one stage |
|---|---|
| The fastest ring | 0.21 ns |
| Another ring | 0.31 ns |

Now find the delay for the slowest and the fastest corner:

```bash
examples/lab_b/lab_b.py ring --corner ss
```

```text
Delay of one stage  0.336 ns
```

```bash
examples/lab_b/lab_b.py ring --corner ff
```

```text
Delay of one stage  0.131 ns
```

**Question 8.** A classmate writes: "The model gives 0.19 ns and the paper gives 0.21 ns, so the model is correct within 10 %." What is wrong with this sentence? Write a better one.

## Step 7: Find a mistake in the layout

A layout must have the same transistors as its schematic. LVS compares them. Make a schematic with a mistake: a load of 24 µm, although the layout has 12 µm.

```bash
sed 's/w=12u/w=24u/' examples/inverter/inverter.cir > build/lab_b/wrong.cir
klayout -b -r tech/lvs/freegan.lvs -rd input=examples/inverter/inverter.gds \
  -rd schematic=build/lab_b/wrong.cir \
  -rd report=build/lab_b/wrong.lvsdb -rd netlist=build/lab_b/extracted.cir
```

```text
LVS: no match
```

LVS also writes the circuit that it found in the layout. Look at it:

```bash
grep '^X' build/lab_b/extracted.cir
```

```text
X$1 vdd out out SUB hemt_d w=12u l=2u lgs=2u lgd=2u nf=1
X$2 out in gnd SUB hemt_e w=36u l=2u lgs=2u lgd=2u nf=2
```

**Question 9.** Would the simulation of `wrong.cir` show you this mistake? Would DRC?

## What you learned

- Two transistor curves are enough to estimate the levels of a gate.
- In this kind of logic, the ratio of the two widths sets the output low, the speed, and the power.
- A simulation and a measurement can agree for the wrong reason. Always look for a second comparison.
- One measured chip is not a typical chip.

Compare your answers with [the answers](lab_b_answers.md). Then continue with [Lab C](lab_c.md), which adds a second switch to the inverter. To see how well the kit predicts other published circuits, read the [prediction tests](../../validation/README.md). Most of them failed, and they say why.
