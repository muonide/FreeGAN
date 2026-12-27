# Target devices of v0.1

**Status:** Draft. The owner chose the devices on 2026-12-26.

v0.1 needs two transistors for a 5 V logic inverter: an e-mode HEMT that switches, and a d-mode HEMT that serves as the load. This page gives the public data for them. `data/benchmark.csv` has all the values, and `data/README.md` explains the files.

## Limits that are already set

| Item | Value |
|---|---|
| Logic supply voltage | 5 V |
| E-mode threshold voltage | 1.4 V, from `yuan2022thesis` |
| D-mode threshold voltage | −1 V, from `yuan2022thesis` |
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
| Buffer | µm | 2.65 | 3.65 | 5 | open |
| AlN nucleation | nm | 200 | 200 | 200 | 200 |

## Sources for the model fit

No public source found has every curve for both devices from one wafer. `yuan2022thesis` is the closest, so it is the main source.

| Need | Source | Why |
|---|---|---|
| DC and gate current of both devices | `yuan2022thesis` | Both devices come from one wafer, with the same geometry, contact resistance, and sheet resistance. Transfer curves are at a drain voltage of 0.5 V. |
| E-mode temperature trend | `yuan2022thesis`, `xie2023dtco` | Transfer, output, and gate current curves of the same design from 25 °C to 300 °C, and trends up to 500 °C |
| D-mode temperature trend | `xie2023dtco` | The load current of the same design at 25 °C, 300 °C, and 500 °C |
| C-V | `zhai2025lowvoltage` | The only C-V data. The layers differ, so scale it with care. |
| Self-heating | `wang2022thermal`, `gonzalez2022rth` | Two methods on Si give 11 and 13.7 K·mm/W. |
| Comparison with another process | `zhai2025lowvoltage`, `jia2021inverter` | A second e-mode device, and a second pair from one wafer |
| Check of the finished circuit | `yuan2022thesis`, `yuan2022ring` | Ring oscillators from the same process at 5 V, with the sizes of the transistors |

## Why the d-mode threshold is −1 V

The project compared three published devices. The owner chose −1 V.

| Threshold voltage | Source | For | Against |
|---|---|---|---|
| −1 V (chosen) | `yuan2022thesis` | It comes from the same wafer as an e-mode device at 1.4 V. The same process made ring oscillators at 5 V. | Above 25 °C, only its load current is published. The gate has no insulator, so gate current starts at about 1 V. A load with its gate tied to its source stays below that. |
| −4 V | `huang2018vth` | The curves cover 25 °C to 150 °C. | It comes from a different wafer than any e-mode device here. At 5 V, the load saturates over only a small part of the output swing. |
| −14.5 V | `jia2021inverter` | It comes from the same wafer as an e-mode device at 1.2 V. | At 5 V, the load acts as a resistor. |

A d-mode load with its gate tied to its source saturates when its drain voltage exceeds the absolute value of the threshold voltage.

## Gaps

- No curve is below 25 °C. The model at −40 °C is an extrapolation.
- No source gives the gate capacitance of the d-mode device.
- For a d-mode threshold voltage near −1 V, no source gives a transfer curve above room temperature. `xie2023dtco` gives only the current at a gate voltage of 0 V.
- The published inverter and the published transistors of `yuan2022thesis` do not agree at 300 °C. The switching point differs by 0.4 V. [Test D](../validation/temperature.md) explains it.
- The gate current of the e-mode device at 5 V ranges from 0.0002 mA/mm to 1.5 mA/mm between processes. A high value loads the stage before it.
- No source gives the gate-to-drain and drain-to-source capacitance of a small logic device. The EPC2040 data sheet gives them for a large part. FreeGaN does not scale them, because the gate width of that part is not public.
- `zhai2025lowvoltage` does not state the gate length of its DC curves. The 0.8 µm in `data/devices.csv` is inferred from the other figures.
