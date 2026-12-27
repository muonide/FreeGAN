# Model fit

`fit.py` fits MVSG 3.2.0 to the curves in `data/curves/`, and writes the model cards to `models/cards/`.

| File | Content |
|---|---|
| `fit.py` | The fit. It runs ngspice for each trial card. |
| `targets.yaml` | The curves, the fixed values, and the free parameters with their limits |
| `summary.json` | The errors, the threshold voltages, and the parameters of each fit |
| `*.png` | The fits against the published curves |

## Run the fit

Run these commands in the [FreeGaN container](../../docker/README.md). They replace the cards.

```bash
models/mvsg/build.sh /tmp/mvsg
models/fit/fit.py /tmp/mvsg
tests/models/run_cards.py /tmp/mvsg
```

The fit takes about 5 minutes on 4 cores.

The cards in this repository come from the container `hpretl/iic-osic-tools:2026.12`, where a second run gave the same cards, byte for byte. The FreeGaN container has other versions of NumPy and SciPy, so its cards are not identical. The errors of the drain current change by less than 0.1 percentage points, and the threshold voltages change by less than 5 mV. Some parameters of the gate current change much more, because the curves do not fix them well.

## Results

The logic of v0.1 uses the first two devices. They come from one wafer of `yuan2022thesis`. `jia2021_e` and `jia2021_d` are the pair of another process, for the [prediction test](../../validation/README.md). `zhai2025_e` is for comparison.

The Gate 2 limits are 10 % for the drain current, 0.1 V for the threshold voltage, and 15 % for the capacitance.

| Target | Card | Curves | Drain current, RMS | Threshold voltage, paper | Threshold voltage, model | C-V, RMS |
|---|---|---|---|---|---|---|
| `yuan2022_e` | `hemt_e` | DC, 25 °C | 3.9 % | 1.78 V | 1.75 V | No data |
| `yuan2022_d` | `hemt_d` | DC, 25 °C | 7.5 % | −0.79 V | −0.81 V | No data |
| `yuan2022_e2` | None | DC, 25 °C and 150 °C | 7.8 % | 1.80 V and 1.88 V | 1.77 V and 1.81 V | No data |
| `huang2018_d` | None | DC, 25 °C to 150 °C | **19.1 %** | −4.08 V and −3.80 V | −4.12 V and −3.83 V | No data |
| `jia2021_e` | `jia2021_e` | DC, 25 °C and 200 °C | 6.5 % | 1.38 V and 1.17 V | 1.33 V and 1.18 V | No data |
| `jia2021_d` | `jia2021_d` | DC, 25 °C and 200 °C | 4.3 % | −13.59 V and −12.03 V | −13.60 V and −12.02 V | No data |
| `zhai2025_e` | `zhai2025_e` | Pulsed, 25 °C | 7.0 % | 2.16 V | 2.25 V | 11.6 % |
| `zhai2025_e_dc` | None | DC, 25 °C | **17.2 %** | 3.13 V to 3.31 V | 2.82 V | **22.0 %** |

All targets with a card meet the limits for which they have data. The capacitance check of Gate 2 is still open for the v0.1 pair.

- The drain current error is relative. It covers all points above 5 % of the largest current of the device. Below this level, `summary.json` gives the error in decades.
- The threshold voltage comes from a line through the steepest 0.6 V of the transfer curve. The thesis states 1.4 V and −1 V for its pair, which is another definition. The model parameters `vto` are 1.57 V and −0.96 V.
- `yuan2022_e2` gives the temperature coefficients of `hemt_e`. It is another device of the e-mode design.
- `huang2018_d` gives the temperature coefficients of the current of `hemt_d`: `epsilon`, `vzeta`, and `rct1`. Its card would be poor, because its output curves show about 22 % more error than its transfer curves at every temperature. A constant error does not change the trend. The threshold voltage and the swing of `hemt_d` still follow `yuan2022_e2`, because the gate of `huang2018_d` has an insulator.
- `tss` is not a parameter of MVSG. MVSG keeps the subthreshold swing constant over temperature, but the measured swing grows. The cards multiply `ss` and `alpha` by 1 + `tss` × (T − 25 °C). T is the temperature of the simulation, without the self-heating.

## Circuit check

`tests/models/run_cards.py` runs each card in ngspice and Xyce at −40, 25, and 150 °C. This table shows the inverter and the 7-stage ring oscillator of the v0.1 pair at 5 V. The switch is 36 µm wide, and the load is 12 µm wide.

| Temperature | Output low | Switching point | Noise margin, low | Noise margin, high | Delay of one stage |
|---|---|---|---|---|---|
| −40 °C | 0.18 V | 2.3 V | 1.7 V | 2.6 V | 0.10 ns |
| 25 °C | 0.26 V | 2.4 V | 1.7 V | 2.5 V | 0.17 ns |
| 150 °C | 0.41 V | 2.6 V | 1.8 V | 2.2 V | 0.33 ns |

The best published ring of this design has 0.21 ns at 25 °C, and another one has 0.31 ns. The fit does not use these values. The [prediction test](../../validation/README.md) compares them with a ring that includes its wires. The delay depends on the assumed fringing capacitances: 2e-10 F/m instead of 1e-10 F/m gives 0.19 ns, and 3e-10 F/m gives 0.22 ns.

## Why the DC curves of Zhai 2025 have no card

The threshold voltage of this device depends on the measurement:

| Measurement | Threshold voltage |
|---|---|
| Middle of the C-V step, 100 kHz | About 2.0 V |
| Pulsed transfer curve | 2.2 V |
| DC transfer curves | 3.1 V to 3.3 V |

The threshold voltage moves up by about 1 V in the slow DC sweep. Charge trapping in the gate stack can explain this. MVSG has one threshold voltage for all three measurements, so it cannot fit the DC curves and the C-V curve together. Without the C-V curve, the DC error falls to 9 %, but six parameters stop at their limits.

The pulsed curves and the C-V curve agree with each other. They are also closer to the conditions in a logic circuit. Thus the card `zhai2025_e` uses them.

### Convergence in ngspice

The default integration method of ngspice stopped one ring oscillator, `jia2021_e` at −40 °C, with the message "Timestep too small". With `method=gear` it finished, so the test uses this method. We also ran the ring oscillator of the v0.1 pair at six temperatures from −40 °C to 150 °C, with both methods, and with `minc` at 1e-12 F/m and 3e-12 F/m. All 24 runs finished.

## Parameters that stop at a limit

`summary.json` lists them for each target. These matter for the cards:

| Target | Parameter | Meaning |
|---|---|---|
| `yuan2022_e` | `fracs` = 0.2 | A lower value makes the gate current fall at a high gate voltage, which is not physical. |
| `yuan2022_d` | `vx0` = 2.5e5 m/s, `beta` = 6, `mtheta` and `vtheta` near 0 | The current at VGS = 1 V is about 6 % too low, and no parameter can increase it more. |
| `jia2021_e` | `vx0` = 2.5e5 m/s | The mobility limits the current. The curves do not show the velocity. |
| `jia2021_e` | `delta1` = 0 | The curves show no DIBL. |
| `jia2021_e` | `ijs`, `vgsats`, `fracs`, `irecs` | These gate current parameters depend on each other. |

## Limits of the cards

- **No data below 25 °C.** At −40 °C, the cards are extrapolations.
- **Temperature.** `hemt_d` takes its temperature coefficients from two other devices. Seven of the parameters of `yuan2022_e2` stop at a limit, so its coefficients hold only together. `zhai2025_e` takes its coefficients from `jia2021_e`.
- **Capacitance.** Only `zhai2025_e` has C-V data. The other gate capacitances come from the layer thicknesses. The fringing capacitances of all the cards are assumptions.
- **Gate current of `hemt_e`.** The fit covers currents above 1 µA/mm. At a lower gate voltage, the model has up to 10,000 times too much gate current. It is still small for the circuit, but it hides the off current. The temperature trend of the gate current is an assumption.
- **Off current of `jia2021_e`.** It has no point below 6 mA/mm, so its swing and its leakage at 0 V are not reliable.
- **Geometry.** Each card comes from one gate length and one set of spacings. The subcircuits accept other values of `l`, `lgs`, and `lgd`, but the results are then extrapolations. For `zhai2025_e`, the gate length is inferred, and the gate-to-source spacing is assumed.
- **p-GaN stack.** The cards put the series capacitance of the p-GaN layer and the barrier into `cg`, and do not use the p-GaN option of MVSG. With this option, the drain current error of `yuan2022_e` was 15 %.

## The size of `minc`

MVSG needs a small capacitance on its inner nodes, but it does not scale it with the width. The cards use 1e-12 F for each meter of width. We ran a ring oscillator with a test load in ngspice, with an earlier fit of these cards:

| `minc` for each meter of width | Period, `jia2021_e` | Period, `zhai2025_e` |
|---|---|---|
| 1e-13 F | Failed | Failed |
| 1e-12 F | 2.99 ns | 1.41 ns |
| 3e-12 F | 3.06 ns | 1.49 ns |
| 1e-11 F | 3.31 ns | 1.76 ns |

A value of 1e-16 F on a 10 µm device is the same as 1e-11 F for each meter. It makes these rings 11 % and 25 % slower.

## Fit a new device or a new model version

1. Add the curves to `data/curves/`.
2. Add a target to `targets.yaml`.
3. Run `fit.py --only NAME`.

For a new version of MVSG, change `models/mvsg/` and run the full fit again.
