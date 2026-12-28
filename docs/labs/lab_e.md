# Lab E: A boost converter with your own logic

In [Lab C](lab_c.md), you connected gates to a circuit. In [Lab D](lab_d.md), a gate driver switched a power transistor. Now you put both together: your own logic controls a power converter that makes about 47 V from 24 V.

**Time:** about 60 to 90 minutes. This is an estimate, because no student has tested the lab yet. The longest command takes 30 seconds to one minute.

## Goals

After this lab you can:

- explain how a switch and an inductor make a higher voltage, and calculate it.
- design the logic that controls the switch, and test it alone before you use it.
- check your netlist against a finished chip layout.
- find where a converter loses its power, and say which parts matter.
- explain why a converter needs a slow start and a load.

## What you need

- Labs A to D.
- The tool container and the compiled model. Do steps 1 and 2 of the [quick start](../../README.md#quick-start).

Run each command in the container, from the top of the repository. Open the plots in `build/lab_e/` on your own computer. Each command replaces its last plot.

**This lab is a simulation only. Do not build this circuit.** Its output can rise far above 47 V, as you will see in step 7. Such voltages can injure you, and a charged capacitor keeps them after you switch the supply off. The circuit has no protection.

## Background

![Circuit of the boost converter](converter.svg)

An inductor keeps its current flowing. The converter uses this in two steps:

1. **The switch is on.** The inductor lies between 24 V and the ground, so its current rises. The rectifier, a diode, blocks. The capacitor alone feeds the load.
2. **The switch is off.** The current must go somewhere, so it pushes through the rectifier into the output. For this, the inductor lifts the switch node above the output voltage.

The switch does this one million times per second. The signal `pwm` controls it: when `pwm` is high, the driver turns the switch on. The part of the time that `pwm` is high is the duty cycle D.

## Step 1: Calculate first

After some time, each period is like the one before. Then the inductor current must fall as much as it rises. The change of the current is proportional to the voltage over the inductor and to the time:

24 V × D = (Vout − 24 V) × (1 − D), so **Vout = 24 V ÷ (1 − D)**

**Calculate these values, and write them down.** The switch is on for exactly half of each period, D = 0.5.

| Value | How |
|---|---|
| Output voltage | The formula above |
| Power to the load | Vout² ÷ 2.7 kΩ |
| Mean inductor current | The same power comes from the 24 V input, if nothing is lost. |
| Rise of the inductor current while the switch is on | 24 V × 0.5 µs ÷ 680 µH |
| Highest inductor current | The mean current, plus half of the rise |

You will compare them with the simulation in step 4.

## Step 2: Design the logic

Your logic has two inputs and one output:

| Signal | Job |
|---|---|
| `clk` | A clock with 2 MHz. It is **not** sure that it is high for half of the time. |
| `stop` | While it is high, the switch must stay off. |
| `pwm` | The output. It has 1 MHz, and it is high for exactly half of the time. |

You have three cells: the inverter and the NOR gate from Lab C, and a new one, the flip-flop `dff_x1`.

**The flip-flop is a memory for one bit.** At the moment when `clk` goes from low to high, it copies its input `d` to its output `q`. At all other times, `q` does not change.

Make the template ready:

```bash
mkdir -p build/lab_e
cp examples/lab_e/control.cir build/lab_e/control.cir
```

Open `build/lab_e/control.cir` in a text editor on your own computer, and **replace each `???` with the name of a net.** These questions help:

- `q` must change at each rising edge of `clk`. What must `d` be, if `q` is high now? And if `q` is low now?
- `pwm` comes from the NOR gate, which is high if none of its inputs is high. Which two signals must be low when the switch is on?

<!-- The test of the labs does this step for the student:
```bash
cp examples/lab_e/control_answer.cir build/lab_e/control.cir
```
-->

## Step 3: Test the logic alone

Always test a small part before you put it into a large circuit. The next command gives your logic a clock. After 5 µs, it sets `stop` to high.

```bash
examples/lab_e/lab_e.py logic
```

```text
                         frequency  high for
clk                       2.00 MHz      50 %
pwm                       1.00 MHz      50 %
pwm while stop is high    0.00 MHz       0 %
```

Open `build/lab_e/logic.png` to see the signals. If your numbers are different, this table helps:

| You see | Look here |
|---|---|
| `pwm` never changes | Is `d` the opposite of `q`? Does the inverter have its input first, and its output second? |
| `pwm` has 2 MHz | `pwm` follows `clk`. The NOR gate must use the output of the flip-flop. |
| `pwm` is not always low while `stop` is high | `stop` must go to the NOR gate. |

If you do not find the mistake, look at `examples/lab_e/control_answer.cir`.

Now use a bad clock, which is high for only 30 % of the time:

```bash
examples/lab_e/lab_e.py logic --clock-duty 30
```

```text
clk                       2.00 MHz      30 %
pwm                       1.00 MHz      50 %
```

**Question 1.** Why does the clock not change the duty cycle of `pwm`?

**Question 2.** A classmate leaves the logic out, and connects a clock with 1 MHz directly to the driver. The clock is high for 30 % of the time. Which output voltage does the formula give?

## Step 4: Run the converter

Now your logic controls the converter. This simulation has your gates, the driver of Lab D, `hemt_p`, and the parts beside the chip. It takes 30 seconds to one minute.

```bash
examples/lab_e/lab_e.py converter
```

```text
Output voltage                47.3 V
Mean inductor current         35.7 mA
Highest inductor current      43.8 mA
Highest drain voltage         48.2 V
Power to the load              828 mW
```

A real converter needs hundreds of periods until each period is like the one before. The script starts close to this state, so it needs only a few.

Open `build/lab_e/converter.png`, and find the two steps from the background. The plot leaves out short spikes of the current at the edges.

**Question 3.** Compare the simulation with your values from step 1. The output voltage is 0.7 V lower. Name two parts that take some of this voltage.

**Before you run the next command,** predict the output voltage for an input of 12 V.

```bash
examples/lab_e/lab_e.py converter --input 12
```

```text
Output voltage                23.5 V
Power to the load              204 mW
```

**Question 4.** With half of the input voltage, the load gets only a quarter of the power. Why?

## Step 5: Where the power goes

The converter loses power in six places: the logic, the gate driver, the switch at its edges, the switch while it is on, the rectifier, and the winding of the inductor. **Before you continue,** write down which one you think is the largest, and which one is the smallest.

```bash
examples/lab_e/lab_e.py converter --losses
```

```text
Losses
  Logic                         25 mW
  Gate driver                   14 mW
  Switch, at the edges          13 mW
  Switch, while it is on         3 mW
  Rectifier                     10 mW
  Winding of the inductor        3 mW
  Sum                           68 mW
Efficiency                    92.4 %
```

The efficiency is the power to the load, divided by all the power that goes in.

The loss at the edges is the least certain number here, because measurements do not confirm the switching times of `hemt_p`. A real chip can have a clearly different value.

In this simulation, the logic and the driver together cause more than half of the loss, although no power for the load goes through them.

**Question 5.** The logic has the largest loss of all. Use the rule from Lab C: about how many outputs of its gates are low at the same time?

**Question 6.** Imagine a converter for ten times the power, with a switch and a driver that are ten times wider. The logic stays the same. Assume that all the other losses also grow by ten. What is the efficiency? What does this say about small converters?

## Step 6: Is your logic on the chip?

The kit has a finished layout of this converter chip, with the logic, the driver, and the power transistor. In Lab B, you used LVS to compare a layout with a schematic. Now build a schematic with your own logic, and compare it with this chip:

```bash
cat libs/stdcell/freegan_stdcell.cir build/lab_e/control.cir > build/lab_e/chip.cir
echo >> build/lab_e/chip.cir
sed -n '/subckt gate_driver/,$p' examples/boost/boost.cir >> build/lab_e/chip.cir
klayout -b -r tech/lvs/freegan.lvs -rd input=examples/boost/boost.gds \
  -rd schematic=build/lab_e/chip.cir \
  -rd report=build/lab_e/chip.lvsdb -rd netlist=build/lab_e/extracted.cir
```

```text
LVS: match
```

The first three commands write your logic, the cells, the driver, and the power transistor to one file.

A match means that your circuit and the chip have the same transistors with the same connections: 30 transistors in total. [The page of the converter](../../examples/boost/README.md) shows a picture of the layout.

If step 3 gave the correct result, but LVS finds no match, you have found another circuit that does the same job. This is not a mistake.

**Question 7.** Make a copy of your netlist. In the copy, connect the NOR gate to `d` instead of `q`. Does the test of step 3 find this change? Does LVS? Use the option `--control` for the test, with the name of your copy.

<!-- The test of the labs checks the answer to question 7:
```bash
sed 's/^Xnor q /Xnor d /' build/lab_e/control.cir > build/lab_e/other.cir
examples/lab_e/lab_e.py logic --control build/lab_e/other.cir
```
```text
pwm                       1.00 MHz      50 %
pwm while stop is high    0.00 MHz       0 %
```
```bash
cat libs/stdcell/freegan_stdcell.cir build/lab_e/other.cir > build/lab_e/chip2.cir
sed -n '/subckt gate_driver/,$p' examples/boost/boost.cir >> build/lab_e/chip2.cir
klayout -b -r tech/lvs/freegan.lvs -rd input=examples/boost/boost.gds \
  -rd schematic=build/lab_e/chip2.cir \
  -rd report=build/lab_e/chip2.lvsdb -rd netlist=build/lab_e/extracted2.cir || true
```
```text
LVS: no match
```
-->

## Step 7: Start it, and break it

Until now, the converter was already running. At the start, the output capacitor is empty.

The next simulations have up to 2300 periods. With the complete chip, they take about 40 minutes. So this command uses a simple model: a switch with the on-resistance and the largest current of `hemt_p`, and no logic. It takes some seconds.

First, the input rises slowly from 0 V to 24 V, in 2 ms:

```bash
examples/lab_e/lab_e.py start --ramp 2
```

```text
Highest inductor current       49 mA
Highest output voltage       48.0 V
```

The driver of this kit is tested up to 50 mA. **Predict what happens** if the input rises ten times faster, and if somebody simply plugs it in, so that the input rises in 1 µs:

```bash
examples/lab_e/lab_e.py start --ramp 0.2
```

```text
Highest inductor current       98 mA
Highest output voltage       50.2 V
```

```bash
examples/lab_e/lab_e.py start --ramp 0.001
```

```text
Highest inductor current      381 mA
Highest output voltage       62.6 V
```

Open `build/lab_e/start.png` after each command. The dashed line is the limit of 50 mA.

**Question 8.** Why does a fast start need so much current? Hint: the charge of a capacitor is its capacitance times its voltage.

Now the converter runs at 47 V, and somebody removes the load. **Predict the output voltage.** Does it stay at 47 V, fall, or rise?

```bash
examples/lab_e/lab_e.py start --no-load
```

```text
Highest output voltage       95.6 V
Above 80 V after              1.5 ms
```

The output rises, and it does not stop. The transistor breaks down at 100 V, and the kit uses a limit of 80 V.

**Question 9.** Where does the energy for this come from, and why does it not go away?

**Question 10.** Something else can go wrong: the clock stops while `pwm` is high, and `stop` stays low. What does your logic do, and what does the inductor current do?

**Can you trust the simple model?** The kit has simulations with the real transistor model for the same cases, in [startup.csv](../../examples/boost/startup.csv):

| Case | Simple model | Real transistor model |
|---|---|---|
| Input rises in 2 ms | 49 mA, 48.0 V | 49 mA, 47.5 V |
| Input rises in 0.2 ms | 98 mA, 50.2 V | 98 mA, 49.7 V |
| Input rises in 1 µs | 381 mA, 62.6 V | 374 mA, 59.7 V |
| The load is removed | Above 80 V after 1.5 ms | Above 80 V after 1.6 ms |

A simple model is often good enough for a question like this. But you only know that after you compare it with a better one.

## What this simulation leaves out

- **Trapping.** The on-resistance of a real GaN transistor is higher for some time after each off phase.
- **The core of the inductor.** Its losses are missing. They can be as large as the loss in the winding, or larger.
- **Speed.** The model of the logic is probably too fast. At 1 MHz, this matters little.
- **Control.** Nothing measures the output voltage. If the input or the load changes, nothing corrects the output.
- **Protection.** Nothing stops a high current, or a high voltage.
- **A real chip.** Nobody has made this chip. Its logic transistors and its power transistor come from two laboratories.

## What you learned

- An inductor and a switch can make a higher voltage. The duty cycle sets this voltage.
- A flip-flop that divides a clock by two makes a signal with a duty cycle of exactly 50 %.
- Test a small part alone, before you test the complete circuit.
- In a small converter, the control can lose more power than the power path.
- The steady state is only a part of the story. Most circuits break at the start, or when something goes wrong.

Compare your answers with [the answers](lab_e_answers.md). You have now followed one signal from a single transistor to a power converter. To continue, read how the [converter](../../examples/boost/README.md) was designed, or look for an open problem in the [limitations](../limitations.md).
