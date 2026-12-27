# Limitations

**This is a preview, not a release.** This page says what FreeGaN 0.1.0-preview.1 does not model, and where its results can be wrong.

FreeGaN is a predictive kit for education and research. You cannot manufacture a chip with it, and it does not match a real foundry process.

## No gate has passed

The [development plan](plan/freegan_plan.pdf) has a gate at the end of each phase. A later phase cannot release work that depends on a failed gate. The preview shows the path early, but it does not replace the gates.

| Gate | What is missing |
|---|---|
| 0, scope and rules | Two outside reviewers for the process specification |
| 1, public data | Only the devices for 5 V logic have data. Some quantities have fewer than three sources. `data/fewer_sources.yaml` lists the reasons. |
| 2, models | Corners, capacitance data for the logic pair, and tests at all corners in both simulators |
| 3 and later | Parasitic extraction, and most of the other checks |

## Models

### Valid range

| Condition | Range with data | What happens outside it |
|---|---|---|
| Gate length, and both gate spacings | 2 µm each | The model accepts other values, but nobody has checked the results. The DRC deck gives a `FIT` warning. |
| Drain voltage | 0 V to 5 V | Extrapolation |
| Gate voltage | `hemt_e`: 0 V to 5 V. `hemt_d`: up to 1 V. | Extrapolation |
| Temperature | 25 °C for both devices, and 150 °C for the current of an e-mode device | Extrapolation, see below |

### Temperature

- **No data below 25 °C.** No public source that we found has curves there. The specification goes down to −40 °C, so results between −40 °C and 25 °C are extrapolations.
- **The d-mode trend is borrowed.** The current of `hemt_d` follows the d-mode device of another paper, and its threshold voltage follows an e-mode device.
- **The subthreshold swing of `hemt_e` has the wrong trend.** In the model, it falls from 153 mV/dec at 25 °C to 128 mV/dec at 150 °C. In the published curves of a similar device, it rises from 91 mV/dec to 140 mV/dec. Do not use the off current at a high temperature.

### Speed

- **The capacitances are not measured.** No public source gives C-V data for the logic pair. The gate capacitance comes from the layer thicknesses, and the fringing capacitances are assumptions.
- **The delay is uncertain.** The 7-stage ring oscillator gives 0.17 ns for each stage at 25 °C. The thesis shows 0.21 ns in one figure and 0.31 ns in another, for the same circuit. Other fringing capacitances, two or three times larger, give 0.19 ns and 0.22 ns.
- **There is no parasitic extraction.** The simulation has no wire resistance and no wire capacitance.

### Effects that are missing

- **Corners.** There is one typical card for each device. The kit does not show the spread of a process.
- **Trapping.** The model has no dynamic on-resistance, and no shift of the threshold voltage under stress.
- **Gate current.** Below 1 µA/mm, the model can have up to 10,000 times too much gate current. It then hides the real off current.
- **Breakdown and reliability.** The model does not stop at the limits of the device. The specification sets 15 V for the drain, and a commercial part sets 6 V for the gate.

### High voltage

The preview has no power device. With placeholder values, one of 18 switching tests of MVSG at 400 V still fails in ngspice, and field plates are not tested. All 18 tests pass in Xyce. [The model decision](model_decision.md) has the details.

[models/fit/README.md](../models/fit/README.md) gives the error of each fit.

## Layout

- **The design rules are estimates.** They come from a few public numbers, not from a fab. [design_rules.md](design_rules.md) gives the reason for each one.
- **Only the inverter needs are covered.** There are rules for the two HEMTs, metal1, via1, and metal2. Metal3, metal4, the RDL, and the other devices have only layer numbers.
- **Some checks do not exist.** The DRC deck does not check the current density, the metal density, or the spacing at a high voltage.

## Threshold voltages

The specification uses the values from the text of the thesis, 1.4 V and −1 V. A line through the steepest part of the published curves gives 1.78 V and −0.79 V, and the models follow the curves. Both are correct for their definition. [Lab A](labs/lab_a.md) explains the difference.

## Tools

- The container is for x86-64 computers only.
- We tested the quick start on Linux only.
- No person outside the project has tested the quick start or Lab A. The plan asks for a student who completes Lab A without help.

## Help to close a gap

These gaps need something that is not in the kit:

- public C-V data for a low-voltage e-mode or d-mode GaN HEMT.
- public curves below 25 °C.
- one device expert and one EDA expert, to review the [process specification](spec/process_spec.md).
- people who do Lab A and tell us where they get stuck.

Read [CONTRIBUTING.md](../CONTRIBUTING.md) first. FreeGaN accepts only public information.
