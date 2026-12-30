# Limitations

**This is a preview, not a release.** This page says what FreeGAN 0.1.0-preview.1 does not model, and where its results can be wrong.

FreeGAN is a predictive kit for education and research. You cannot manufacture a chip with it, and it does not match a real foundry process.

## No gate has passed

The [development plan](plan/freegan_plan.pdf) has a gate at the end of each phase. A later phase cannot release work that depends on a failed gate. The preview shows the path early, but it does not replace the gates.

| Gate | What is missing |
|---|---|
| 0, scope and rules | Two outside reviewers for the process specification |
| 1, public data | Only the devices for 5 V logic have data. Some quantities have fewer than three sources. `data/fewer_sources.yaml` lists the reasons. |
| 2, models | Capacitance data for the logic pair. The corners exist, but they are not reviewed. |
| 3 and later | Most of the checks |

## Models

### Valid range

| Condition | Range with data | What happens outside it |
|---|---|---|
| Gate length, and both gate spacings | 2 µm each | The model accepts other values, but nobody has checked the results. The DRC deck gives a `FIT` warning. |
| Drain voltage | 0 V to 5 V | Extrapolation |
| Gate voltage | `hemt_e`: 0 V to 5 V. `hemt_d`: up to 1 V. | Extrapolation |
| Temperature | `hemt_e`: 25 °C to 300 °C. `hemt_d`: 25 °C, and the load current at 300 °C and 500 °C | Extrapolation, see below |

### Temperature

- **No data below 25 °C.** No public source that we found has curves there. The specification goes down to −40 °C, so results between −40 °C and 25 °C are extrapolations.
- **The d-mode trend has little data.** Above 25 °C, only the current at a gate voltage of 0 V is published. This is the operating point of a load in the logic cells.
- **The subthreshold swing of `hemt_e` starts too high.** In the model, it rises from 155 mV/dec at 25 °C to 223 mV/dec at 150 °C. In the published curves of a similar device, it rises from 91 mV/dec to 140 mV/dec. Do not use the off current at a high temperature.
- **The current of `hemt_e` still falls a little too fast.** At 150 °C, it is 12 % to 19 % below three published trends that the fit does not use.
- **Circuits at a high temperature are less certain.** From 25 °C to 150 °C, the delay grows by 96 % in the model, and by 75 % in the measurement. We found no published noise margins of this process between 25 °C and 300 °C.
- **The published circuits and transistors do not agree at 300 °C.** The switching point of the published inverter is 0.4 V lower than the published transistor curves give. We do not know why, and no model of these curves can correct it.
- **The output low of a logic gate is a little too low.** At 25 °C, the inverter of the published size gives 0.28 V, and the measurement gives 0.33 V. The published transistor curves have an offset of about 0.03 V at a low drain voltage, and the model does not follow it. [models/fit/README.md](../models/fit/README.md#low-drain-voltage) explains this.
- **Do not use the kit above 150 °C.** At 300 °C, the model predicts the output low of published circuits, but not the switching point and the noise margins. [Test D](../validation/temperature.md) failed: only 8 of 23 values are inside the limits.
- **Do not trust a prediction for another process.** [Test E](../validation/open_papers.md) used the same method for two other published processes, and only 9 of 50 values are inside the limits. The published transistor curves miss the same inverters without any model. A [review of the open literature](../review/README.md) found only two sources whose transistors and inverters agree in every check that we could make, both at 25 °C.

### Speed

- **The capacitances are not measured.** No public source gives C-V data for the logic pair. The gate capacitance comes from the layer thicknesses, and the fringing capacitances are assumptions.
- **The delay is uncertain.** The 7-stage ring oscillator with its wires gives 0.19 ns for each stage at 25 °C. The best published ring has 0.21 ns, and another ring of the same design has 0.31 ns. Thus the model is probably too fast for a typical chip. Other fringing capacitances, two or three times larger, give 0.22 ns and 0.24 ns.
- **The wire extraction is small.** It finds the capacitance of the wires, but not their resistance. It is too slow for more than about 20 transistors. It does not support the resistor and the capacitor. [extraction.md](extraction.md) has the details.

### Logic cells

- **Nobody has made these cells.** Their timing files have the errors of the models. In [test C](../validation/sequential.md), only 9 of 28 predictions for a published flip-flop, latch, and logic gates were inside the limits. Newer cards give 17 of 28, but that is not a blind test.
- **Place and route is for small blocks.** Each gate draws current all the time, so some hundred gates use about 1 W. The flow does not check the heat, the current density, or the dynamic power. [platform/README.md](../platform/README.md#limits) lists its limits.
- **The flip-flop time is not confirmed.** The model gives a setup time of 1 ns for the published flip-flop, and two measurements give 9 ns and 21 ns. We think that the pads and the wires of the test cause most of this.

### Effects that are missing

- **Spread.** The corners come from one small sample of e-mode devices. The spread of the d-mode device is an assumption. There are no models for the mismatch between two transistors on one chip.
- **Trapping.** The model has no dynamic on-resistance, and no shift of the threshold voltage under stress.
- **Gate current.** Below 1 µA/mm, the model can have up to 10,000 times too much gate current. It then hides the real off current. At a gate voltage of 5 V and a drain voltage of 0.5 V, it has 3.4 mA/mm, and the published transistor has 1.5 mA/mm. So a gate that drives other gates uses a little too much power.
- **Breakdown and reliability.** The model does not stop at the limits of the device, so a 5 V circuit with a supply of 60 V simulates to the end. In ngspice, `.option warn=1` prints a warning above the limits. It checks the drain and the gate against the source, without the sign, so it does not find a gate voltage between −4 V and −6 V. Xyce prints no warning. The specification sets 15 V for the drain, and a commercial part sets 6 V for the gate.

### Resistor, capacitor, and bond pad

- **Most of the values are assumptions.** [passives.md](passives.md) lists them. The kit has no measured resistor or capacitor of this process.
- **The resistance changes a lot with temperature.** At 150 °C, the model gives about 2.1 times the value at 25 °C. The published value for another channel gives 1.7.
- **There are no corners and no spread** for the resistor and the capacitor.
- **The pads have no protection.** A static discharge can destroy a gate that connects to a pad.

### High voltage

There is one power device, `hemt_p` for 100 V. It has a model card and a layout with design rules, but no corners. [power_device.md](power_device.md) gives its data and its limits. These matter most:

- **It comes from a 200 V transistor** of the same laboratory, with a shorter drain region. Its on-resistance is 9 % higher than that of the published 100 V transistor.
- **Its threshold voltage has a large spread.** The laboratory publishes 2.1 V to 2.9 V. The card has 2.3 V.
- **Its on-resistance grows too little with heat**, by a factor of 1.84 between 25 °C and 150 °C. The published factor is 1.94.
- **Its switching times are not confirmed.** In [test F](../validation/gate_driver.md), only 3 of 7 predictions for two published circuits were inside the limits. This test used the first card, with a threshold voltage of 3.8 V. The packages and the driver of these circuits are not fully published, and this caused part of the errors.
- **It has no trapping.** The losses of a converter are too low.
- **The [gate driver](../libs/power/README.md) has little margin.** Its highest gate voltage is 0.17 V below the limit, and it works only up to 50 mA for a 1 mm transistor. It needs the 5 V supply before the 6.5 V supply.
- **The [boost converter](../examples/boost/README.md) has no control loop and no protection.** It needs a slow start and a load. Without a load, its output rises above the limit of the transistor. Its simulation leaves out the losses in the core of the inductor.
- **The metal is too thin for a large transistor.** Metal1 adds 9 % to 29 % to the on-resistance of a 1 mm transistor. The gate driver and the boost converter include 19 %, for their layout. The model card alone does not include it.

At 400 V, with placeholder values, one of 18 switching tests of MVSG still fails in ngspice. All 18 tests pass in Xyce. [The model decision](model_decision.md) has the details.

[models/fit/README.md](../models/fit/README.md) gives the error of each fit.

## Layout

- **The design rules are estimates.** They come from a few public numbers, not from a fab. [design_rules.md](design_rules.md) gives the reason for each one.
- **Not all devices are covered.** There are rules for the two logic HEMTs, the 100 V HEMT, the resistor, the capacitor, the bond pad, and the four metals. The RDL and the other devices have only layer numbers.
- **Metal3 and metal4 are assumptions.** The published process has two metals. [Decision 0007](decisions/0007-metal3-and-metal4.md) gives the reasons for their values.
- **Some checks do not exist.** LVS finds a logic transistor on the drain net of a 100 V transistor, but no check follows a high voltage through a transistor that is on. The DRC deck does not check the current density, the metal density, or the oxide between two metals at a high voltage.

## Threshold voltages

The specification uses the values from the text of the thesis, 1.4 V and −1 V. A line through the steepest part of the published curves gives 1.78 V and −0.79 V, and the models follow the curves. Both are correct for their definition. [Lab A](labs/lab_a.md) explains the difference.

## Tools

- The container is for x86-64 computers only.
- We tested the quick start on Linux only.
- No person outside the project has tested the quick start, or a lab. The plan asks for a student who completes Lab A without help.

## Help to close a gap

These gaps need something that is not in the kit:

- public C-V data for a low-voltage e-mode or d-mode GaN HEMT.
- public curves below 25 °C.
- one device expert and one EDA expert, to review the [process specification](spec/process_spec.md).
- people who do a lab and tell us where they get stuck.

Read [CONTRIBUTING.md](../CONTRIBUTING.md) first. FreeGAN accepts only public information.
