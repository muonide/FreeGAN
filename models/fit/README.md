# Model fit

`fit.py` fits MVSG 3.2.0 to the curves in `data/curves/`, and writes the model cards to `models/cards/`.

| File | Content |
|---|---|
| `fit.py` | The fit. It runs ngspice for each trial card. |
| `targets.yaml` | The curves, the fixed values, and the free parameters with their limits |
| `summary.json` | The errors, the threshold voltages, and the parameters of each fit |
| `*.png` | The fits against the published curves |

## Run the fit

Use the container `hpretl/iic-osic-tools:2026.12`. The FreeGaN container does not have SciPy and Matplotlib yet. A second run gave the same cards, byte for byte.

```bash
models/mvsg/build.sh /tmp/mvsg
models/fit/fit.py /tmp/mvsg
tests/models/run_cards.py /tmp/mvsg
```

The fit takes about 7 minutes on 4 cores.

## Results

The Gate 2 limits are 10 % for the drain current, 0.1 V for the threshold voltage, and 15 % for the capacitance.

| Target | Curves | Drain current, RMS | Threshold voltage, paper | Threshold voltage, model | C-V, RMS | Gate 2 fit limits |
|---|---|---|---|---|---|---|
| `jia2021_e`, 25 °C | DC | 6.5 % (both temperatures) | 1.38 V | 1.33 V | No data | Pass, without C-V |
| `jia2021_e`, 200 °C | DC | | 1.17 V | 1.18 V | No data | Pass, without C-V |
| `zhai2025_e` | Pulsed | 7.0 % | 2.16 V | 2.25 V | 11.6 % | Pass, at 25 °C only |
| `zhai2025_e_dc` | DC | **17.2 %** | 3.13 V to 3.31 V | 2.82 V | **22.0 %** | **Fail.** No card |

- The drain current error is relative. It covers all points above 5 % of the largest current of the device. Below this level, `summary.json` gives the error in decades.
- The threshold voltage comes from a line through the steepest 0.6 V of the transfer curve.
- `run_cards.py` runs both cards in ngspice and Xyce at −40, 25, and 150 °C.

## Why the DC curves of Zhai 2025 have no card

The threshold voltage of this device depends on the measurement:

| Measurement | Threshold voltage |
|---|---|
| Middle of the C-V step, 100 kHz | About 2.0 V |
| Pulsed transfer curve | 2.2 V |
| DC transfer curves | 3.1 V to 3.3 V |

The threshold voltage moves up by about 1 V in the slow DC sweep. Charge trapping in the gate stack can explain this. MVSG has one threshold voltage for all three measurements, so it cannot fit the DC curves and the C-V curve together. Without the C-V curve, the DC error falls to 9 %, but six parameters stop at their limits.

The pulsed curves and the C-V curve agree with each other. They are also closer to the conditions in a logic circuit. Thus the card uses them.

## Parameters that stop at a limit

| Target | Parameter | Meaning |
|---|---|---|
| Both cards | `vx0` = 2.5e5 m/s | The mobility limits the current of these long gates. The curves do not show the velocity. Do not use the cards for a shorter gate. |
| Both cards | `irecs` = 1e-12 A/m | The secondary gate leakage is not necessary. |
| `jia2021_e` | `delta1` = 0 | The curves show no DIBL. |
| `jia2021_e` | `ijs`, `vgsats`, `fracs` | These gate current parameters depend on each other. |
| `zhai2025_e` | `beta` = 1 | The model has a softer knee than the paper. |

## Limits of the cards

- **No data below 25 °C.** At −40 °C, the cards are extrapolations.
- **Subthreshold.** `jia2021_e` has no point below 6 mA/mm. Its swing of 173 mV/dec and its leakage at 0 V are not reliable. The pulsed subthreshold error of `zhai2025_e` is 0.8 decades.
- **Gate current.** The error is 0.3 to 0.4 decades. At 200 °C, the model is up to about 6 times too high at 6 V. The fit does not use the reverse gate current at 200 °C, because MVSG cannot follow its temperature dependence.
- **Capacitance.** `jia2021_e` has no C-V data. Its gate capacitance is scaled from `zhai2025_e`. The fringing capacitances of both cards are assumptions. The delay of a circuit depends on them.
- **Geometry.** Each card is for one gate length and one set of spacings. For `zhai2025_e`, the gate length is inferred, and the gate-to-source spacing is assumed.
- **Temperature.** `zhai2025_e` takes its temperature coefficients from `jia2021_e`.
- **p-GaN stack.** The C-V curve gives the series capacitance of the p-GaN layer and the barrier. The cards put it into `cg`, and do not use the p-GaN option of MVSG.

## The size of `minc`

MVSG needs a small capacitance on its inner nodes, but it does not scale it with the width. The cards use 1e-12 F for each meter of width. We ran a ring oscillator with a placeholder load in ngspice:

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
