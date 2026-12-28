# Lab D: Gate driver and switching losses

In [Lab C](lab_c.md), your gates switched 5 V. Now a logic signal switches a power transistor at 50 V. The logic is too weak for this, so a gate driver stands between them. In this lab, you find out how strong the driver must be, and what each switching edge costs.

**Time:** about 60 to 90 minutes. This is an estimate, because no student has tested the lab yet. No command takes more than about 10 seconds.

## Goals

After this lab you can:

- estimate the time to charge a gate from a charge and a current.
- explain why the driver has a supply of 6.5 V, although the logic has 5 V.
- find the energy of a switching edge in a plot, and calculate the lost power.
- choose the size of a driver for a frequency.
- find a mistake in a driver that a simple test does not show.

## What you need

- Labs A to C.
- The tool container and the compiled model. Do steps 1 and 2 of the [quick start](../../README.md#quick-start).

Run each command in the container, from the top of the repository. Open the plots in `build/lab_d/` on your own computer. Each command replaces its last plot.

## Background

`hemt_p` is the power transistor of the kit. It is an e-mode transistor like `hemt_e`, but for 100 V. Here it has a width of 1 mm.

| | `hemt_e`, the logic switch | `hemt_p`, the power transistor |
|---|---|---|
| Threshold voltage | 1.3 V to 1.8 V, see Lab A | 2.3 V |
| Width in this lab | 18 µm | 1000 µm |
| Highest drain voltage | 15 V | 100 V |

The circuit has two inverters, one after the other. You know both from Lab B: a load at the top, and a switch at the bottom.

![Gate driver and power transistor in the test circuit](driver_test.svg)

When the input goes high, stage 1 goes low. Then the switch of stage 2 turns off, and its load charges the gate of `hemt_p`. When the input goes low, the switch of stage 2 pulls the gate down.

The inductor at 50 V keeps its current flowing. When `hemt_p` is off, the current goes through the diode. When `hemt_p` turns on, it must take over the complete current before its drain voltage can fall. The current is about 50 mA at the turn-on, and about 70 mA at the turn-off, because it rises while the transistor is on.

All results come from simulations. Nobody has made this chip.

**Do not trust the switching times and energies as real values.** Measurements of real circuits do not confirm them. A real transistor can switch much faster or more slowly. Use the numbers to compare one design with another, and to learn what causes a change.

## Step 1: Can the logic do it alone?

First, give both stages the size of a normal logic gate: a load of 6 µm, a switch of 18 µm, and 5 V.

The gate of `hemt_p` needs a charge of about 10 pC until the drain voltage has fallen to half. The load of stage 2 brings this charge. In Lab C, you saw its power: 3.5 mW at 5 V.

**Before you run the command,** calculate the current of the load from this power. Then calculate the time to bring 10 pC. Remember that current is charge per time: 1 mA is 1 pC per ns.

```bash
examples/lab_d/lab_d.py edges --switch 18 --load 6 --supply 5
```

```text
Delay to turn on                   16.13 ns
Fall time of the drain             15.94 ns
Drain voltage when on               0.56 V
Power of the driver, off            3.84 mW
```

The delay is the time from the input to the point where the drain is at 25 V. The fall time goes from 45 V to 5 V.

So the logic can switch the power transistor, but slowly. Slow edges cost energy, as you will see in step 4.

## Step 2: The driver of the kit

In the driver of the kit, stage 2 has a load of 36 µm, a switch of 288 µm, and its own supply of 6.5 V. The load is six times wider than in step 1. **Predict the new delay to turn on.** Then run the command:

```bash
examples/lab_d/lab_d.py edges
```

```text
Delay to turn on                    4.30 ns
Delay to turn off                   2.98 ns
Fall time of the drain              2.49 ns
Drain voltage when on               0.47 V
Highest gate voltage                6.51 V
Power of the driver, off           29.88 mW
Power of the driver, on             3.52 mW
```

![Input, gate, and drain at both edges](driver_edges.png)

Look at the blue line at the turn-on. The gate voltage rises, stops for some time at about 3.9 V, and rises again. The flat part is the Miller plateau. During this time, the drain voltage falls.

**Question 1.** The load is six times wider. Why is the delay not six times shorter?

**Question 2.** Where does the current of the load go during the plateau? Hint: a transistor also has a capacitance between its gate and its drain.

**Question 3.** The driver uses 30 mW when `hemt_p` is off, but only 3.5 mW when it is on. Which rule from Lab C explains this?

## Step 3: Why 6.5 V?

A second supply is extra work for the user of the chip. Does the driver also work with 5 V?

```bash
examples/lab_d/lab_d.py edges --supply 5
```

```text
Delay to turn on                    4.38 ns
Drain voltage when on               0.60 V
```

This looks fine. **Before you continue,** think of Labs B and C. What do you test next?

The option `--slowest` takes a slow chip at 150 °C. Its supplies are 5 % too low, and `hemt_p` has a threshold voltage that is 0.57 V higher. It is then 2.9 V, the highest value that the laboratory publishes.

```bash
examples/lab_d/lab_d.py edges --supply 5 --slowest
```

```text
Delay to turn on                    does not switch
Drain voltage when on              50.32 V
```

```bash
examples/lab_d/lab_d.py edges --slowest
```

```text
Delay to turn on                   16.70 ns
Drain voltage when on               0.96 V
```

With 5 V, the power transistor of this chip never turns on completely. With 6.5 V, it does.

**Question 4.** Why not use 10 V, to be really safe? Look for the limit of the gate voltage in [the driver's page](../../libs/power/README.md#results).

## Step 4: Where the energy goes

A transistor that is off has a high voltage and no current. A transistor that is on has a current and almost no voltage. In both states, voltage × current is small. But during an edge, it has both, and this power heats the transistor.

```bash
examples/lab_d/lab_d.py energy
```

Open `build/lab_d/energy.png`, but **do not read the numbers in the terminal yet.**

![Voltage, current, and power at both edges](driver_energy.png)

The energy is the area under the green line. **Estimate it for the turn-on:** treat the peak as a triangle. Its area is half of its height times its width. 1 W for 1 ns is 1 nJ.

The fast ripple at the turn-off comes from the inductance of the wires. Its positive and negative parts almost cancel, so ignore it.

Now read the terminal:

```text
Energy of the turn-on               5.97 nJ
Energy of the turn-off              1.87 nJ
Energy of both edges                7.83 nJ
  Edges                             7.83 mW
  While it is on                   14.08 mW
  Driver                           16.70 mW
```

The last three lines are the mean power at 1 MHz, when the transistor is on for half of the time. At 1 MHz, both edges happen one million times each second, so 1 nJ gives 1 mW.

Now change the load of stage 2:

```bash
examples/lab_d/lab_d.py energy --load 18
```

```text
Energy of both edges               11.64 nJ
  Driver                            9.96 mW
```

```bash
examples/lab_d/lab_d.py energy --load 72
```

```text
Energy of both edges                5.84 nJ
  Driver                           30.19 mW
```

A strong driver makes the edges cheaper, but it uses more power itself.

**Question 5.** Fill in this table. Which load is the best one at each frequency?

| Load of stage 2 | Edges + driver at 1 MHz | Edges + driver at 10 MHz |
|---|---|---|
| 18 µm | | |
| 36 µm | 7.8 + 16.7 = 24.5 mW | |
| 72 µm | | |

**Question 6.** The part "while it is on" does not change with the frequency. How can you make it smaller, and what gets worse then?

## Step 5: A cheaper driver

The switch of stage 2 is 288 µm wide, and it needs most of the area of the driver. A colleague wants to save area, and makes it 108 µm wide:

```bash
examples/lab_d/lab_d.py edges --switch 108
```

```text
Delay to turn on                    3.68 ns
Delay to turn off                   2.55 ns
Drain voltage when on               0.47 V
```

This driver is smaller, and it is even faster than the driver of the kit. **What could be wrong with it?** Think about it before you continue.

In a power converter, the drain voltage can also rise quickly while the transistor is off, for example when another part of the circuit switches. The next test does this. The input of the driver stays low, and the drain rises by 50 V in 1 ns. **Predict what the gate voltage does.** It should stay near 0 V.

```bash
examples/lab_d/lab_d.py hold
```

```text
Highest gate voltage                1.21 V
```

```bash
examples/lab_d/lab_d.py hold --switch 108
```

```text
Highest gate voltage                2.23 V
```

Open `build/lab_d/hold.png` to see the gate voltage. Now test both drivers on the slowest chip:

```bash
examples/lab_d/lab_d.py hold --slowest
```

```text
Highest gate voltage                2.00 V
```

```bash
examples/lab_d/lab_d.py hold --switch 108 --slowest
```

```text
Highest gate voltage                3.30 V
```

**Question 7.** What pushes the gate up, and why does a wide switch help?

**Question 8.** The threshold voltage of `hemt_p` is 2.3 V in the typical case, and the test of the kit also uses a value that is 0.28 V lower. Is the driver with 108 µm safe? What happens in a power circuit if it is not?

This is a true story. The first driver of this kit had a switch of 108 µm, and it failed this test in 30 of 61 cases.

## Step 6: One supply is missing

The driver has two supplies. When you switch a circuit on, one of them always comes first. The input is low, so `hemt_p` must be off:

```bash
examples/lab_d/lab_d.py supply
```

```text
Gate voltage, input low             0.11 V
```

**Before you run the next command,** follow the circuit in the drawing at the top. The 5 V supply is still at 0 V, and the 6.5 V supply is already on. The input is low. What is the gate voltage?

```bash
examples/lab_d/lab_d.py supply --logic 0
```

```text
Gate voltage, input low             6.50 V
```

The power transistor is fully on, although the input is low.

**Question 9.** Which supply must you switch on first, and which one must you switch off first?

## What this simulation leaves out

- **Trapping.** After a real GaN transistor blocks a high voltage, its on-resistance is higher for some time. The model does not have this effect, so its losses are too low.
- **Speed.** The model of the logic transistors is probably too fast. The switching times of `hemt_p` are not confirmed either.
- **Protection.** Nothing on this chip checks the supplies, the current, or the temperature.
- **Wires.** This lab leaves out the wires of the driver. With them, the delay to turn on is 4.36 ns. The metal of `hemt_p` is included. It adds 0.07 V to the drain voltage in the on state.

The [limitations](../limitations.md#high-voltage) have more details.

## What you learned

- A gate is a capacitor. The charge and the current of the driver give the time to switch.
- Each edge costs energy, so the lost power grows with the frequency.
- A stronger driver makes better edges, but it uses more power itself. The best size depends on the frequency.
- A driver has two jobs: to switch the transistor, and to hold it off. Test both.

Compare your answers with [the answers](lab_d_answers.md). Then continue with [Lab E](lab_e.md), where your own logic controls this driver in a power converter.
