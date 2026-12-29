# Data

This directory holds public data on the transistors that FreeGAN models. `docs/power_device.md` explains the data of the 100 V power transistor. v0.1 covers two transistors for 5 V logic: an enhancement-mode (e-mode) HEMT, which is off at 0 V on the gate, and a depletion-mode (d-mode) HEMT, which is on at 0 V.

| Path | Content |
|---|---|
| `benchmark.csv` | One value per source for each quantity |
| `spread.csv` | The number of sources, the minimum, the median, and the maximum of each quantity |
| `fewer_sources.yaml` | The reason for each quantity that has fewer than three sources |
| `devices.csv` | Geometry, layers, temperatures, reading error, and unknown facts of each measured device |
| `curves/` | The points of the published curves |
| `digitize/` | The tool and the settings that read the curves from the papers |
| `derive_values.py` | The calculation of each value that comes from a curve |

`docs/target_devices.md` explains what the data say and how to use them.

## Curves

Each row is one point. `device_id` points to `devices.csv`. The five circuit files have no `device_id`. Points with the same `curve_id` make one curve.

| File | Content |
|---|---|
| `circuit_delay.csv` | Delay of one stage of ring oscillators, against supply voltage and temperature. Not for the model fit. |
| `circuit_levels.csv` | Output levels and noise margins of inverters against supply voltage, at 300 °C. Not for the model fit. |
| `circuit_transfer.csv` | Output voltage of an inverter against its input voltage. Not for the model fit. |
| `circuit_setup.csv` | Setup time of flip-flops against temperature. Not for the model fit. |
| `circuit_waveform.csv` | Output voltage of a latch, a flip-flop, and logic gates against time, at 300 °C. Not for the model fit. |
| `dc_output.csv` | Drain current against drain voltage |
| `dc_transfer.csv` | Drain current against gate voltage |
| `drain_cv.csv` | Capacitances between the terminals against drain voltage, at a gate voltage of 0 V, per meter of gate width |
| `gate_charge.csv` | Gate charge of a complete transistor against gate voltage, in nC. The paper does not give the width. |
| `gate_current.csv` | Absolute gate current against gate voltage |
| `gate_cv.csv` | Gate capacitance against gate voltage, per gate area |
| `off_state.csv` | Drain leakage against drain voltage |
| `ron_vs_lgd.csv` | On-resistance against the gate-to-drain distance |
| `self_heating.csv` | Temperature rise against power |
| `temperature_trend.csv` | Current, threshold voltage, and on-resistance against temperature. The fit does not use them. They check the cards. |

- Currents are per meter of gate width. 1 A/m is 1 mA/mm.
- To get the capacitance per meter of gate width, multiply it by the gate length in meters.
- A temperature of 25 °C can also mean room temperature, if the paper does not give a number.
- An empty field means that the paper does not give the value.
- `devices.csv` gives the reading error. It does not include the error of the measurement in the paper.

## Sources and rights

The points in `curves/`, in `review/curves.csv`, and in the circuit files of `validation/` are our readings of published graphs and tables. `provenance/sources.bib` names each publication.

- **Our files:** the readings, the tables, and the scripts have the license of this repository.
- **The publications:** their text and figures keep the copyright and the terms of their owners. Some are open access, and others are not. The license of this repository gives you no rights to them.
- **If you use a curve,** cite the publication that it comes from, and not only FreeGAN.

This repository has no copies of papers or of their figures.

## Known problems in the papers

| Source | Problem | What the data do |
|---|---|---|
| `zhai2025lowvoltage` | The text gives a threshold voltage of 1.6 V. That is the voltage at about 10 µA/mm. A line through the steep part of the curve gives 3.2 V. | `benchmark.csv` uses 3.2 V, because most of the other sources use a line. |
| `yuan2022thesis`, Fig. 2-4 | The text gives threshold voltages of 1.4 V and −1 V. A line through the steep part of the curves gives 1.8 V and −0.8 V. If you subtract half the drain voltage, it gives 1.5 V and −1.0 V. | `benchmark.csv` uses the values from the text. |
| `yuan2022thesis`, Fig. 2-4(a) | The text gives a subthreshold swing of 75 mV/dec. The curve gives 122 mV/dec. The curve in Fig. 2-5 gives 78 mV/dec. | All the curves are kept. |
| `yuan2022thesis`, Fig. 2-5 | The device is not the one in Fig. 2-4. Its current is about 20 % lower, and falls to 0.40 at 150 °C. Three other measurements of the design give 0.57 to 0.65. | It has its own `device_id`, and the model fit does not use it. |
| `xie2023dtco`, Fig. 4 | The caption gives widths of 36 µm and 12 µm. The currents agree with the thesis only for 100 µm and 33.3 µm. | The data use 100 µm and 33.3 µm. |
| `yuan2022thesis`, Fig. 4-2 | At 300 °C, the switching point of the inverter is 0.4 V lower than the transistor curves give. | All the curves are kept. |
| `yuan2022thesis`, Fig. 4-3 | Two panels give different ring oscillator delays for the same supply and temperature: 0.21 ns and 0.31 ns. They are different samples. `yuan2022ring` says that the first one is the best ring. | `benchmark.csv` uses 0.21 ns, with an uncertainty of 0.1 ns. `circuit_delay.csv` has both. |
| `jia2021inverter`, Fig. 3(a) | The right panel has its own current ticks, without numbers. They differ from the left panel by about 12 %. | The tool uses the ticks of the right panel. They agree with the output curves. |
| `jia2021inverter`, Fig. 3(b) | The transconductance axis does not agree with the current. | The curve is left out. |
| `jia2021inverter`, Fig. 3(b) | The transfer and output curves of the d-mode device differ by about 2 V near pinch-off. | Both are kept. Do not fit both with one threshold voltage. |
| `jia2021inverter`, Fig. 3(b) | The gate voltages of the d-mode output curves at 200 °C are not clear. | The curves are left out. |
| `jia2021inverter`, Fig. 4 | The current axis for the d-mode gate has ticks without numbers. | The curve is left out. |
| `yuan2022thesis`, Fig. 4-6(e), and `xie2023dtco`, Fig. 5(d) | They give 9 ns and 21 ns for the setup time of the same flip-flop at 25 °C. They are different samples. | `circuit_setup.csv` has both. |
| `lee2023mishemt`, Figs. 1 and 3 | At 25 °C and the same bias, the output curves give less current than the transfer curve. For the e-mode device, this equals a shift of the gate voltage by about 0.8 V. | Both are kept. A model fit lies between them. |
| `wang2025trigate`, Fig. 2 | At a drain voltage of 10 V, the output curves of the e-mode device give 35 % less current than the transfer curve at a gate voltage of 3 V to 5 V. For the d-mode device, they give more current at 0 V and less above 1 V. | Both are kept. |
| `wang2025trigate`, Fig. 2(c) | A filled area hides the output curves below about 45 mA/mm. | These curves are left out. |
| `you2019mvsg`, Fig. 4 | The caption gives a drain voltage of 0.1 V for the transfer curves. The label in the plot gives 1 V, and the output curves agree with 1 V. | The data use 1 V. |
| `you2019mvsg`, Figs. 2(a) and 2(b) | These curves of the 200 V device give an on-resistance of 17 Ω·mm. Fig. 2(c) gives 5.9 Ω·mm for the same device. | The curves of Figs. 2(a) and 2(b) are left out. |
| `you2019mvsg`, Figs. 2 and 4 | At a gate voltage of 7 V, the largest current per width of the 200 V device is about 34 % below that of the low-voltage device. | Both are kept. The model fit uses the 200 V device. |
| `you2019mvsg`, Fig. 4 | The threshold voltage of the low-voltage device is about 3.8 V. Four other sources of imec give 2.1 V to 2.9 V for a power transistor. | The curves are kept. The model fit does not use them. |
| `imec2020ganic`, page 2 | Above a gate voltage of 4 V, the transfer curve has a series resistance of about 0.05 Ω that the output curves do not have. | The model fit uses this curve only up to 4 V. |

## Update the data

To compare the stored curves with the papers, run:

```bash
pip install -r data/digitize/requirements.txt
python data/digitize/digitize.py --check
```

The tool downloads the papers from the PMC Open Access dataset and from the thesis server of MIT. For `xie2023dtco`, save the PDF by hand, because the server sends it only to a browser. The same applies to `lee2023mishemt` and `wang2025trigate`. `digitize/settings.yaml` has the address and the file name. Do not add papers or figures to this repository.

To get the derived values again, run `python data/derive_values.py`. After a change to `provenance/entries/`, run `python tools/make_benchmark.py`.
