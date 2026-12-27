# Lab A: Device curves and parameter extraction

A transistor model turns a set of numbers, the parameters, into curves. Parameter extraction goes the other way: from measured curves to numbers. In this lab you do both for a gallium nitride (GaN) transistor.

**Time:** about 60 to 90 minutes. This is an estimate, because no student has tested the lab yet.

## Goals

After this lab you can:

- read the transfer and output curves of a GaN transistor.
- extract the threshold voltage in several ways, and explain why the results differ.
- split the on-resistance into its parts.
- change a model parameter, and predict which curve moves.
- say where the model is reliable, and where it is not.

## What you need

- The tool container and the compiled model. Do steps 1 and 2 of the [quick start](../../README.md#quick-start).
- Basic knowledge of field-effect transistors: gate, drain, source, and threshold voltage.
- A little practice with a command line. You do not need Python.

Run each command in the container, from the top of the repository. Open the plots in `build/lab_a/` on your own computer.

## Background

In GaN transistors, a thin layer of electrons forms where the AlGaN barrier meets the GaN channel. This layer is the two-dimensional electron gas, or 2DEG. It exists without a gate voltage. A transistor that uses it is a high-electron-mobility transistor, or HEMT.

FreeGaN has two of them:

| Device | Type | At 0 V on the gate |
|---|---|---|
| `hemt_e` | Enhancement mode (e-mode). A p-type GaN layer under the gate removes the 2DEG there. | Off |
| `hemt_d` | Depletion mode (d-mode). The gate metal lies directly on the barrier. | On |

The measured curves come from a public thesis, `yuan2022thesis` in `provenance/sources.bib`. Both devices were on one wafer. The model is MVSG, and its values come from a fit to these curves.

Currents are in mA for each mm of gate width, because a wider transistor carries more current.

| Symbol | Meaning |
|---|---|
| VGS | Voltage from the gate to the source |
| VDS | Voltage from the drain to the source |

## Step 1: Transfer curve

A transfer curve shows the drain current against VGS, at a fixed VDS. Here VDS is 0.5 V.

```bash
examples/lab_a/lab_a.py transfer hemt_e
```

Open `build/lab_a/transfer_hemt_e.png`. Both plots show the same data. The left plot has a linear current axis, and the right plot has a logarithmic one.

![Transfer curves of hemt_e](transfer_hemt_e.png)

On the right plot, the model does not follow the points below 1 V. There, the gate current of the model is too high, and it flows out through the drain. The sharp dips are the places where the current changes its sign. The currents are tiny, less than 0.0001 mA/mm, so ignore this part of the curve in this lab.

Look at the netlist too: `build/lab_a/transfer_hemt_e.cir`. It has one transistor, one swept gate voltage, and one fixed drain voltage.

**Before you continue:** find the threshold voltage by eye on the left plot. Put a ruler along the steepest part of the curve, and read where it crosses zero current. Write the value down.

**Expected result:** your ruler crosses zero between 1.7 V and 1.9 V.

## Step 2: Threshold voltage

The thesis says that the threshold voltage of this device is 1.4 V. Your ruler gave a higher value. Now extract it in four ways:

```bash
examples/lab_a/lab_a.py threshold hemt_e
```

```text
Paper at 25 °C, model at 25 °C
                                     paper   model
Steepest line                         1.78    1.75 V
Steepest line, minus half of VDS      1.53    1.50 V
Constant current, 0.01 mA/mm          1.26    1.27 V
Constant current, 1 mA/mm             1.60    1.64 V
Subthreshold swing                     137     155 mV/dec
```

| Method | What it does |
|---|---|
| Steepest line | The same as your ruler |
| Minus half of VDS | At a low VDS, the current of a simple transistor is proportional to VGS − Vth − VDS/2. The ruler finds Vth + VDS/2, so this method subtracts VDS/2. |
| Constant current | The gate voltage where the current reaches a chosen value. Here there are two choices. |

The `paper` column uses the measured points, and the `model` column uses the simulation. The subthreshold swing is the gate voltage that changes the current by a factor of 10, when the transistor is almost off.

A threshold voltage is not one physical number that you can measure. It depends on the definition. The four methods give values from 1.26 V to 1.78 V for one curve. The thesis does not state its definition next to its value.

**Question 1.** On the logarithmic plot, read the measured current at 1.4 V. Which constant current would give the 1.4 V of the thesis?

**Question 2.** Paper X reports a threshold voltage of 1.4 V, and paper Y reports 1.8 V. What must you know before you say that device Y has the higher threshold voltage?

## Step 3: Output curves and on-resistance

An output curve shows the drain current against VDS, at a fixed VGS.

```bash
examples/lab_a/lab_a.py output hemt_e
```

```text
On-resistance at VGS = 5 V
  Paper at 25 °C: 7.2 ohm*mm
  Model at 25 °C: 7.0 ohm*mm
RMS error of the model: 1.6 % of the largest current
```

![Output curves of hemt_e](output_hemt_e.png)

At a low VDS, the transistor acts as a resistor. Its on-resistance is the inverse slope of the curve there. At a higher VDS, the current stops rising: the transistor saturates.

The on-resistance has three parts in series:

| Part | How to calculate it |
|---|---|
| Two ohmic contacts | 2 × 0.46 Ω·mm, the contact resistance `access.rc` |
| 2DEG beside the gate | 460 Ω/sq × 4 µm. This is the sheet resistance `access.rsh`, times the spacings on both sides of the gate, 2 µm each. |
| Channel under the gate | The rest |

`params/logic_hemt.yaml` has both values, and points to their sources.

**Question 3.** Calculate the three parts from the measured on-resistance. Which part is the largest?

**Question 4.** At VGS = 5 V, the on-resistance of the model agrees with the measured one within 3 %. But at VDS = 0.1 V, the measured current is 10 mA/mm, and the model has 13 mA/mm. How can both be true? Hint: calculate the measured current at 0.1 V from the on-resistance.

## Step 4: Change the model

Now go the other way: change a parameter, and see which curve moves. Copy the model card first, so that the kit does not change:

```bash
cp models/cards/ngspice/hemt_e.lib build/lab_a/my_card.lib
```

The parameter `vto` sets the threshold voltage of the model. Raise it by 0.2 V, from 1.576 to 1.776. Use an editor, or this command:

```bash
sed -i 's/vto=1.576/vto=1.776/' build/lab_a/my_card.lib
```

**Before you run the next command,** write down your prediction. How much does each threshold voltage change? Does the on-resistance change?

```bash
examples/lab_a/lab_a.py threshold hemt_e --card build/lab_a/my_card.lib
examples/lab_a/lab_a.py output hemt_e --card build/lab_a/my_card.lib
```

```text
Steepest line                         1.78    1.95 V
Steepest line, minus half of VDS      1.53    1.70 V
Constant current, 0.01 mA/mm          1.26    1.47 V
Constant current, 1 mA/mm             1.60    1.84 V
  Model at 25 °C: 7.1 ohm*mm
RMS error of the model: 5.4 % of the largest current
```

A fit does this many times. It changes the parameters until the error is as small as possible. [models/fit/README.md](../../models/fit/README.md) describes the fit of this card.

**Question 5.** Start again from a new copy of the card, and double the contact resistances `rcs` and `rcd`. Predict the new on-resistance of the model. Then check it.

## Step 5: The d-mode transistor

Repeat the extraction for `hemt_d`:

```bash
examples/lab_a/lab_a.py transfer hemt_d
examples/lab_a/lab_a.py threshold hemt_d
examples/lab_a/lab_a.py output hemt_d
```

```text
Steepest line                        -0.79   -0.81 V
Steepest line, minus half of VDS     -1.04   -1.06 V
Constant current, 0.01 mA/mm         -1.19   -1.20 V
Constant current, 1 mA/mm            -0.95   -0.93 V
RMS error of the model: 2.3 % of the largest current
```

The thesis gives −1 V for this device.

**Question 6.** Which of the four methods gives the value nearest to the text for the d-mode device? Does the same method work for the e-mode device?

**Question 7.** In a FreeGaN inverter, the d-mode transistor is the load, with its gate connected to its source. Find its curve in the output plot. Above which VDS is the current almost constant?

## Step 6: Where the model stops

Simulate the e-mode transistor at 150 °C. The published points in this comparison are still at 25 °C.

```bash
examples/lab_a/lab_a.py threshold hemt_e --temp 150
examples/lab_a/lab_a.py output hemt_e --temp 150
```

```text
Subthreshold swing                     137     223 mV/dec
  Paper at 25 °C: 7.2 ohm*mm
  Model at 150 °C: 14.1 ohm*mm
```

Heat makes the electrons scatter more, so the on-resistance rises. This direction is correct.

The swing also rises, from 155 mV/dec to 223 mV/dec. In the published curves of another device of the same design, it rises from 91 mV/dec at 25 °C to 140 mV/dec at 150 °C. Both rise by about the same factor, but the model starts from a higher value.

**Question 8.** Read the [limitations](../limitations.md). Name two results from this model that you would not use in a report without a warning.

## What you learned

- One curve gives several threshold voltages. Always give the definition with the value.
- The transistor is more than its channel. The contacts and the 2DEG beside the gate add resistance.
- A small total error does not mean that every part of the curve is correct.
- A model is reliable only where data support it.

Compare your answers with [the answers](lab_a_answers.md). Then continue with [the inverter](../../examples/inverter/README.md), which uses both transistors.
