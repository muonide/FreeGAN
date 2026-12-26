# Target devices of v0.1

**Status:** Draft. The d-mode threshold voltage is open.

v0.1 needs two transistors for a 5 V logic inverter: an e-mode HEMT that switches, and a d-mode HEMT that serves as the load. This page gives the public data for them. `data/benchmark.csv` has all the values, and `data/README.md` explains the files.

## Limits that are already set

| Item | Value |
|---|---|
| Logic supply voltage | 5 V |
| Device voltage class | 15 V |
| Temperature | −40 °C to 150 °C |
| Largest gate voltage | 6 V, from the data sheet of a commercial 15 V part |

## Range of the public data

The values are at room temperature. The table shows only quantities with at least three independent sources.

| Quantity | Unit | Sources | Minimum | Median | Maximum |
|---|---|---|---|---|---|
| E-mode threshold voltage | V | 6 | 1.2 | 2.45 | 3.6 |
| E-mode on-resistance times width | Ω·mm | 4 | 2.8 | 7 | 10 |
| E-mode largest drain current | mA/mm | 4 | 270 | 306 | 537 |
| E-mode subthreshold swing | mV/dec | 3 | 75 | 134 | 249 |
| D-mode threshold voltage | V | 5 | −14.5 | −4.05 | −1 |
| D-mode on-resistance times width | Ω·mm | 3 | 5.1 | 13 | 19 |
| D-mode largest drain current | mA/mm | 3 | 274 | 332 | 378 |
| Sheet resistance outside the gate | Ω/sq | 4 | 320 | 526 | 765 |
| Contact resistance times width | Ω·mm | 3 | 0.4 | 0.46 | 0.6 |
| Thermal resistance times width | K·mm/W | 3 | 11 | 13.7 | 35 |

The devices have different lengths and gate voltages, so the spread is not a process variation. `data/spread.csv` has the other quantities.

## Layers

| Layer | Unit | Minimum | Median | Maximum | Draft value |
|---|---|---|---|---|---|
| p-GaN gate | nm | 70 | 80 | 90 | 80 |
| AlGaN barrier | nm | 12.2 | 15 | 20 | 15 |
| Al fraction of the barrier | none | 0.13 | 0.23 | 0.25 | open |
| GaN channel | nm | 150 | 325 | 400 | open |
| Buffer | µm | 2.65 | 3.5 | 5 | open |
| AlN nucleation | nm | 200 | 200 | 200 | 200 |

## Sources for the model fit

No public source found has every curve for both devices from one wafer.

| Need | Source | Why |
|---|---|---|
| E-mode DC, gate current, and C-V | `zhai2025lowvoltage` | Clean curves at 25 °C, with subthreshold, pulsed, and C-V data |
| E-mode temperature trend | `jia2021inverter` | Curves at 25 °C and 200 °C |
| D-mode DC and temperature trend | `huang2018vth` | Curves at six temperatures from 25 °C to 150 °C |
| E-mode and d-mode from one wafer | `jia2021inverter`, `yuan2022thesis` | The first has curves in `data/curves/`. The second has only values from the text so far. |
| Self-heating | `wang2022thermal`, `gonzalez2022rth` | Two methods on Si give 11 and 13.7 K·mm/W |
| Check of the finished circuit | `yuan2022ring` | Ring oscillators at 5 V, with the sizes of the transistors |

## Open choice: the d-mode device

| Threshold voltage | Source | For | Against |
|---|---|---|---|
| −1 V | `yuan2022thesis` | It comes from the same wafer as an e-mode device at 1.4 V. The same process made ring oscillators at 5 V. | The curves are not in this repository yet. |
| −4 V | `huang2018vth` | The curves cover 25 °C to 150 °C. | It comes from a different wafer than any e-mode device here. At 5 V, the load saturates over only a small part of the output swing. |
| −14.5 V | `jia2021inverter` | It comes from the same wafer as an e-mode device at 1.2 V. | At 5 V, the load acts as a resistor. |

A d-mode load with its gate tied to its source saturates when its drain voltage exceeds the absolute value of the threshold voltage.

## Gaps

- No curve is below 25 °C. The model at −40 °C is an extrapolation.
- No source gives the gate capacitance of the d-mode device.
- No source gives the gate-to-drain and drain-to-source capacitance of a small logic device. The EPC2040 data sheet gives them for a large part. FreeGaN does not scale them, because the gate width of that part is not public.
- `zhai2025lowvoltage` does not state the gate length of its DC curves. The 0.8 µm in `data/devices.csv` is inferred from the other figures.
