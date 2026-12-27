# Review: do published GaN circuits agree with their own transistors?

2026-12-27. This review asks how often the numbers inside one open paper agree with each other, and which data FreeGaN can use. [protocol.md](protocol.md) has the rules. We wrote them before the search, and Section 9 lists every change.

**A mismatch does not prove that a result is wrong.** A paper often shows its best or its typical transistor, and the inverter has two others. Two transistors of one design on one wafer can differ by 0.1 V to 0.2 V in threshold voltage. Heat, trapped charge, and the speed of the measurement also change a curve.

## Result

1. **The open literature is small.** Of 1,761 records on GaN transistors and logic, 529 have some open copy, and 70 of them looked relevant. Only five new papers have static numbers that we can compare. Only two of them have all curves for checks 1 to 3.
2. **No new paper agrees with itself in every check, and most checks agree.** Each of the five has at least one pair of numbers that differ. In `zhu2023nand`, it is a close call: 11 %, with a limit of 10 %.
3. **Load transistors are the weak point.** In the new papers, the output and transfer curves agree for all four n-channel switches that we could check, and differ for all three loads. The difference is 28 %, a factor of 10, and a factor of 70. In two of the papers, the inverter fits the output curves.
4. **At 25 °C, the switching point agrees in four of seven papers** (two of three new ones), inside 0.19 V.
5. **Two sources are sound at 25 °C, and FreeGaN already uses both:** `yuan2022thesis` (MIT) and `jia2021inverter`.

Five new papers are too few for a rate that describes the whole field. They are only the papers that we could open.

## Results by paper

| Paper | Level | Switching point | Output low | Output and transfer curves | Other |
|---|---|---|---|---|---|
| `chen2026cmoshemt` | A | Agrees, 3 of 3 (−0.07 to −0.11 V) | Agrees, 3 of 3 | Switch agrees (1 %). Load differs (factor 10). | The largest transconductance of the switch is 125.9 mS/mm in the text and 176 mS/mm in the figure. |
| `yu2026ingan` | A | Differs (+0.25 V) | Agrees | N-channel agrees (3 %). P-channel differs (28 %), mostly at a low gate voltage. | Thresholds, noise margins, and ring oscillator agree. |
| `nagy2017inverter` | B | Agrees (+0.10 V) | Not possible | Load differs (factor 70). | The supply current agrees with the output curve. The switch is 10 µm wide in the figures and 25 µm in the text. The inverter fits 10 µm. |
| `zhu2018nmos` | B | Not possible | Not possible | Not possible | The noise margins agree. Output low at 300 °C is 0.15 V in the text and 0.21 V in the figure. |

| `zhu2023nand` | B | Not possible | Not possible | Both switches agree (5 % and 2 %), if the transfer curves are at 9 V. | The largest current of the two switches in series is 124.8 mA/mm in the text and 111 mA/mm in the figure. Output low agrees. |

A plus sign means that the transistor curves give the larger value.

- **`yu2026ingan`:** this result is close. With a smooth curve between the gate voltages, and not the shape of the transfer curve, the difference is 0.13 V and agrees.
- **`nagy2017inverter`:** the paper has no output curves of the switch. We used its transfer curve as if the switch were saturated.

- **`zhu2023nand`:** the paper has no curve of the load. At an input of 9 V, its NAND gates and its switches together ask for a load current of about 6 mA. The text gives a load width of 5 µm, so this is about 1.2 A/mm, ten times the largest current of the switches. The current that they ask for also rises by 50 % and 130 %, while the voltage over the load rises by about 10 % ([checks_load.csv](checks_load.csv)). A transistor in saturation does not do that. The paper does not show a cause, so we do not judge this.

Two more papers met the rules, but we could not judge them. The Sandia paper (10.4071/imaps.1832996) has only transfer curves with a logarithmic axis and no drain voltage. The Nanomaterials paper 10.3390/nano14241984 has only waveforms.

### Papers that the project had read before

These papers gave the idea for the review, so they do not count in the main result.

| Paper | Switching point | Output low | Output and transfer curves |
|---|---|---|---|
| `yuan2022thesis`, 25 °C | Agrees (+0.11 V) | Agrees (−0.02 V) | Both agree (5 % and 4 %) |
| `yuan2022thesis`, 300 °C | Differs (+0.37 V) | Not possible | Switch agrees (4 %). Load has no transfer curve. |
| `jia2021inverter`, 25 °C | Agrees, 6 of 6 (+0.09 to +0.13 V) | Agrees (+0.04 V), 1 case possible | Both agree (4 % and 1 %) |
| `lee2023mishemt`, 25 °C | Differs (+0.34 V) | Differs (+0.20 V) | Both differ (26 % and 35 %) |
| `wang2025trigate`, 25 °C | Differs (−0.65 V) | Agrees (−0.08 V, inside the reading interval) | Both differ (49 % and 36 %) |

In four of the six `jia2021inverter` cases, the switching point is below the first point of the transfer curve. There we had to extend the curve.

### Ring oscillators

The delay per stage agrees with the frequency and the number of stages in all five papers that give the three numbers: 10.1109/led.2007.895391, 10.1063/1.4789868, 10.1109/led.2013.2297433, `yu2026ingan`, and Section 5.3 of EPFL thesis 7623. For the first three, we read only the abstract. This check finds arithmetic errors only.

## Which data are sound?

| Use | Data |
|---|---|
| Fit and test of a transistor pair | `yuan2022thesis` and `jia2021inverter`, at 25 °C. We have seen their circuit results, so a new test with them is not blind. |
| Fit of one transistor | The switch of `chen2026cmoshemt`, the two switches of `zhu2023nand` (each is a pair of gates in series), the n-channel transistor of `yu2026ingan`, and the hot switches of `yuan2022thesis` (300 °C) and `jia2021inverter` (200 °C) |
| Only with a warning | The loads of `chen2026cmoshemt` and `nagy2017inverter`: use the output curves, because the inverter fits them. The p-channel transistor of `yu2026ingan`. |
| Not for a pass or fail test | `lee2023mishemt`, `wang2025trigate`, `yu2026ingan`, the NAND gates of `zhu2023nand`, and the inverter of `yuan2022thesis` at 300 °C |
| Kept for a blind test | Section 5.4 of EPFL thesis 7623 ([set_aside.md](set_aside.md)) |

**No paper in this review passes all checks above 25 °C.** The switches of `yuan2022thesis` at 300 °C and `jia2021inverter` at 200 °C agree with themselves (4 % each), so they are usable for a fit of one transistor. The open data that we found cannot confirm the temperature behavior of a model in a circuit.

## Is our own method at fault?

- **Reading.** We read eight curves a second time from an image, with a new axis calibration. The offsets were 0.05 % of an axis ([readings.csv](readings.csv)). The calculation uses 0.5 %. We did not repeat the reading of image figures, or of the curves from earlier work.
- **Method.** On 200 artificial transistor pairs, 95 % of the switching points were inside 0.02 V of the known answer ([checks_method.csv](checks_method.csv)). These transistors have output and transfer curves that agree. Real curves can add an error.
- **Earlier work.** Test E of this project used straight lines between gate voltages. On artificial transistors, that method errs by 0.24 V on average, for steps of 1 V. For `lee2023mishemt` at 25 °C, all three methods give 2.43 V to 2.46 V against 2.09 V, so the earlier finding stays.
- **Limits.** The limit of 0.19 V is generous. A smaller limit would find more differences.

## Search

| Step | Records |
|---|---|
| OpenAlex, 2026-12-27 | 2,823 |
| All sources together: OpenAlex, Crossref, references, and citations | 4,515 |
| After the word filter ([records.csv](records.csv)) | 1,761 |
| With an open copy, as OpenAlex reports it | 529 |
| Selected by title and abstract, and checked ([screening.csv](screening.csv)) | 70 |
| Included | 7 (2 of level A, 4 of level B, 1 of level C) |
| Known before | 7 records of 4 sources |
| Set aside | 1 |
| Not read, because the site refuses automated downloads | 18 |
| Excluded | 37 |

**Limits of the search.** One reader, an AI model, selected the papers, and nobody repeated the selection. Many excluded papers were judged from the abstract. The 18 papers that we could not read include theses and complementary logic papers that can change the result. Most early circuit papers have no open copy. OpenAlex does not know every copy on an author's own page.

## Files

| File | Content |
|---|---|
| `search.py`, `seeds.txt` | The search. Writes `records.csv` and `search_log.json`. |
| `figures.yaml`, `read_figures.py` | The reading of the curves. Writes `curves.csv`. |
| `compare_readings.py` | The second reading. Writes `readings.csv`. |
| `check_papers.py` | Checks 1 to 3, and the test of the method. Writes `checks_inverter.csv`, `checks_curves.csv`, `checks_load.csv`, and `checks_method.csv`. |
| `checks_text.csv` | Checks 4 to 6, made by hand |

To repeat the checks, install NumPy and SciPy, and run `python3 review/check_papers.py`. The two scripts that read figures also need PyMuPDF, Pillow, and PyYAML, and the PDFs. The papers are not in this repository.
