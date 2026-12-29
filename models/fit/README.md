# Model fit

`fit.py` fits MVSG 3.2.0 to the curves in `data/curves/`, and writes the model cards to `models/cards/`.

| File | Content |
|---|---|
| `fit.py` | The fit. It runs ngspice for each trial card. |
| `targets.yaml` | The curves, the fixed values, and the free parameters with their limits |
| `fit_power.py`, `power_targets.yaml` | The fit of the 100 V power transistor, and its settings. The results are in `power/`. |
| `check_trend.py` | It compares the cards with temperature data that the fit does not use, and writes `trend_check.csv`. |
| `summary.json` | The errors, the threshold voltages, and the parameters of each fit |
| `*.png` | The fits against the published curves |

## Run the fit

Run these commands in the [FreeGAN container](../../docker/README.md). They replace the cards.

```bash
models/mvsg/build.sh /tmp/mvsg
models/fit/fit.py /tmp/mvsg
tests/models/run_cards.py /tmp/mvsg
```

The fit takes about 10 minutes on 4 cores.

The cards in this repository come from the container `hpretl/iic-osic-tools:2026.12`, where a second run gave the same cards, byte for byte. The FreeGAN container has other versions of NumPy and SciPy, so its cards are not identical. The errors of the drain current change by less than 0.1 percentage points, and the threshold voltages change by less than 5 mV. Some parameters of the gate current change much more, because the curves do not fix them well.

## Results

The logic of v0.1 uses the first two devices. They come from one wafer of `yuan2022thesis`. `jia2021_e` and `jia2021_d` are the pair of another process, for the [prediction test](../../validation/README.md). `zhai2025_e` is for comparison.

The Gate 2 limits are 10 % for the drain current, 0.1 V for the threshold voltage, and 15 % for the capacitance.

| Target | Card | Curves | Drain current, RMS | Threshold voltage, paper | Threshold voltage, model | C-V, RMS |
|---|---|---|---|---|---|---|
| `yuan2022_e` | `hemt_e` | DC, 25 °C to 300 °C | 4.8 % | 1.78 V | 1.75 V | No data |
| `yuan2022_d` | `hemt_d` | DC, 25 °C, and one curve at 300 °C | 8.0 % | −0.79 V | −0.81 V | No data |
| `jia2021_e` | `jia2021_e` | DC, 25 °C and 200 °C | 6.5 % | 1.38 V and 1.17 V | 1.33 V and 1.18 V | No data |
| `jia2021_d` | `jia2021_d` | DC, 25 °C and 200 °C | 4.2 % | −13.59 V and −12.03 V | −13.61 V and −12.03 V | No data |
| `zhai2025_e` | `zhai2025_e` | Pulsed, 25 °C | 7.0 % | 2.16 V | 2.25 V | 11.6 % |
| `zhai2025_e_dc` | None | DC, 25 °C | **17.2 %** | 3.13 V to 3.31 V | 2.82 V | **22.0 %** |

All targets with a card meet the limits for which they have data. The capacitance check of Gate 2 is still open for the v0.1 pair.

- The drain current error is relative. It covers all points above 5 % of the largest current of the device. Below this level, `summary.json` gives the error in decades.
- The threshold voltage comes from a line through the steepest 0.6 V of the transfer curve. The thesis states 1.4 V and −1 V for its pair, which is another definition. The model parameters `vto` are 1.58 V and −0.96 V.

## Temperature

In round 1 of the [prediction test](../../validation/README.md), the circuits got worse too fast with temperature. Transistor data show four causes. No circuit result is in this list.

| Cause in the old cards | Evidence | Now |
|---|---|---|
| The trend of `hemt_e` came from one unusual transistor, in Fig. 2-5 of `yuan2022thesis`. | At 150 °C, its current falls to 0.40 of its value at 25 °C. Three other measurements of the same design give 0.57 to 0.65. | `hemt_e` uses transfer curves at 25 °C, 100 °C, 200 °C, and 300 °C, and output curves at 25 °C and 300 °C, of the usual design. |
| The trend of `hemt_d` came from another laboratory. | `xie2023dtco`, Fig. 4, has the load current of the right transistor at 25 °C, 300 °C, and 500 °C. | `hemt_d` uses the curves at 25 °C and 300 °C. The curve at 500 °C is a check. |
| The gate current grew with temperature. | The measured forward gate current falls to 0.35 at 150 °C, and to 0.17 at 300 °C. | The cards use the measured gate current at three temperatures. |
| `alpha` grew twice with temperature. | MVSG already multiplies `alpha` by the thermal voltage. | `alpha` is constant. |

The new values and their sources:

| Parameter | Meaning | `hemt_e` | `hemt_d` | Source |
|---|---|---|---|---|
| `epsilon` | Fall of the mobility with temperature, as a power | 2.12 | 2.04 | The fit. Phonon scattering makes the mobility fall in this way. |
| `vtzeta` | Shift of the threshold voltage | +0.14 mV/K | −0.2 mV/K | The fit, and Table II of `xie2023dtco` |
| `rct1`, `rct2` | Contact resistance | 1e-3, 2.2e-5 | 6e-3, 3.6e-6 | Table II of `xie2023dtco` |
| `vzeta` | Velocity | 1000 | 1000 | Table II of `xie2023dtco` |
| `tss` | Subthreshold swing | 1/298 K | 1/298 K | Physical law: the swing is proportional to the absolute temperature. |

`tss` is not a parameter of MVSG, because MVSG keeps the swing constant. The cards multiply `ss` by 1 + `tss` × (T − 25 °C). T is the temperature of the simulation, without the self-heating. The measured swing of the device in Fig. 2-5 grows by 1.39 at 150 °C and 2.15 at 300 °C. The law gives 1.42 and 1.92.

**Check with data that the fit does not use.** `trend_check.csv` has every value.

| Quantity | Temperature | Error, old card | Error, new card |
|---|---|---|---|
| `hemt_e`, saturation current divided by its value at 25 °C | 150 °C | −27 % | −12 % |
| | 300 °C | −42 % | −16 % |
| `hemt_e`, linear current divided by its value at 25 °C | 150 °C | −36 % | −12 % |
| | 300 °C | −61 % | −19 % |
| `hemt_e`, on-resistance | 200 °C | +317 % | −16 % |
| | 300 °C | Negative in the model | −16 % |
| `hemt_d`, load current | 500 °C | Not calculated | +7 % |

These errors are smaller than before, but they are not zero. The current of `hemt_e` still falls too fast in this comparison. The published curves of the same design do not agree with each other within these errors, so one card cannot follow all of them. The thesis also plots a threshold voltage that stays at 1.40 V to 1.46 V up to 300 °C. A line through the curves of the model gives a rise of 0.14 V. The thesis does not state its definition, so we do not know if this is an error.

## Low drain voltage

The switch of a logic gate works at a low drain voltage when its output is low. A published output curve has only about 5 of its 40 points below 0.5 V, so an earlier fit almost ignored this part. The card had 9 % too much current there on average, for gate voltages from 3 V to 5 V, and up to 41 % too much. As a result, the output low of the inverter was too low.

For `hemt_e`, `targets.yaml` now has the key `linear: 0.5`. The points of an output curve below 0.5 V then have the same total weight as the points above it. The change uses transistor curves only, and no circuit result.

| Quantity, at 25 °C | Old card | New card |
|---|---|---|
| Average error of the current below 0.5 V, for gate voltages from 3 V to 5 V | +9 % | +4 % |
| Average error of the current above 0.5 V, for the same curves | 0 % | −2 % |
| Total RMS error of the drain current | 4.7 % | 4.8 % |
| Output low of the inverter at 5 V. The fit does not use it. | 0.26 V | 0.28 V |

**The error does not go to zero, because the published curves do not agree with each other.** At gate voltages of 4.5 V and 5 V, the output curves reach zero current at 0.02 V to 0.03 V, not at 0 V. Below 0.3 V, the curve for 5 V is even below the curve for 4 V. The transfer curve of the same device at a drain voltage of 0.5 V does not show this offset, and has 9 % more current at 5 V. The offset probably comes from the measurement, and MVSG cannot reproduce it. A load line through the published output curves gives an output low of 0.32 V with the offset, and about 0.29 V without it.

`hemt_d` does not use the key. Its fit becomes worse with it, and the load of a logic gate works in saturation.

## Circuit check

`tests/models/run_cards.py` runs each card in ngspice and Xyce at −40, 25, and 150 °C. This table shows the inverter and the 7-stage ring oscillator of the v0.1 pair at 5 V. The switch is 36 µm wide, and the load is 12 µm wide.

| Temperature | Output low | Switching point | Noise margin, low | Noise margin, high | Delay of one stage |
|---|---|---|---|---|---|
| −40 °C | 0.29 V | 2.4 V | 1.6 V | 2.5 V | 0.10 ns |
| 25 °C | 0.28 V | 2.4 V | 1.7 V | 2.5 V | 0.16 ns |
| 150 °C | 0.29 V | 2.4 V | 1.7 V | 2.4 V | 0.32 ns |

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
- **Temperature.** `hemt_d` has one load curve above 25 °C, at a gate voltage of 0 V. Its other temperature values come from Table II of `xie2023dtco`. `zhai2025_e` takes its coefficients from `jia2021_e`.
- **Width of the hot curves.** The caption of Fig. 4 in `xie2023dtco` gives widths of 36 µm and 12 µm. Its currents agree with the thesis only for widths of 100 µm and 33.3 µm, so we use these. The load current at 25 °C then agrees within 4 %.
- **Low drain voltage.** Below 0.5 V, `hemt_e` has 4 % too much current on average for gate voltages from 3 V to 5 V, and up to 30 % too much at a gate voltage of 5 V. [Low drain voltage](#low-drain-voltage) explains this.
- **Capacitance.** Only `zhai2025_e` has C-V data. The other gate capacitances come from the layer thicknesses. The fringing capacitances of all the cards are assumptions.
- **Gate current of `hemt_e`.** The fit covers currents above 1 µA/mm. At a lower gate voltage, the model has up to 10,000 times too much gate current. It is still small for the circuit, but it hides the off current. The temperature trend above 1 µA/mm comes from measured curves.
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

## The 100 V power transistor

`fit_power.py` makes the card `hemt_p` in about two minutes. [docs/power_device.md](../../docs/power_device.md) gives the sources, the checks, and the limits.

1. It fits the current of a 200 V transistor, with the method of `fit.py`.
2. It fits the capacitances of the same transistor. This step keeps the values of step 1.
3. It sets the drain length to 4 µm, the value of the published 100 V transistor.

| Quantity | Error, RMS | Limit of Gate 2 |
|---|---|---|
| Drain current of the output curves, 25 °C to 150 °C | 2.9 % | 10 % |
| Threshold voltage at 25 °C | −0.03 V | 0.1 V |
| Gate-to-source capacitance | 1.7 % | 15 % |
| Drain-to-source capacitance | 8.0 % | 15 % |
| Gate-to-drain capacitance | 6.9 % | 15 % |

The first row counts the points of the output curves above 14 mA/mm. The transfer curve has a drain voltage of only 0.1 V, so all of its currents are smaller. Its error is 0.22 decades, mostly below the threshold voltage, where the published current falls more slowly than that of the model.

Some values need an explanation:

- `cg` comes from a measured gate charge. The slope of the charge is two times larger above the threshold voltage than below it (`hirata2026gate`). We assume that this ratio is the same for the 200 V transistor.
- `rsh` is free, and the fit gives 369 Ω/sq. The published values are 500 Ω/sq and 600 Ω/sq. With 500 Ω/sq, the current at 25 °C and a low drain voltage is 6 % too low, and the on-resistance rises by a factor of only 1.7 up to 150 °C. So `rsh` is an effective value: the curves show how much resistance changes with the gate voltage, but not where the rest of it is.
- `alpha` is free here. `fit.py` links it to `ss` for the logic cards.
- `rth` comes from the fall of the current at a high power. `cth` comes from the logic cards.
- `vtzeta` comes from the low-voltage transistor of `you2019mvsg`, because the hot curves have only one gate voltage.

Five parameters stop at a limit: `ss`, `rcs`, `vzeta`, `irecs`, and `pgsrecs`. The limits of `ss` and `rcs` are our choice of the largest credible value.

`minc` is 1e-11 F for each meter of width, ten times the value of the logic cards. With the lower value, 7 of 108 switching runs stopped in ngspice.

## Fit a new device or a new model version

1. Add the curves to `data/curves/`.
2. Add a target to `targets.yaml`.
3. Run `fit.py --only NAME`.

For a new version of MVSG, change `models/mvsg/` and run the full fit again.
