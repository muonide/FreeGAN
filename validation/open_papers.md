# Prediction test E: inverters of two other processes

This is round 3. Tests A to D used two processes. Test E asks if the same method works for two processes that this project has never fitted. The cards of the kit do not change.

We wrote the rules on this page before we opened either paper. The Git history shows the order.

## Sources

| Source | What it has | License |
|---|---|---|
| Lee et al., 2023, [10.1109/jeds.2023.3253137](https://doi.org/10.1109/jeds.2023.3253137) | E-mode and d-mode transistors with a recessed gate and an insulator, and an inverter, up to 400 °C | CC BY |
| Wang et al., 2025, [10.1063/5.0282818](https://doi.org/10.1063/5.0282818) | E-mode and d-mode tri-gate transistors with an insulator from one wafer, and inverters from 25 °C to 250 °C | CC BY |

## What we knew before the test

We read short summaries of the abstracts, made with the instruction to leave out the inverter values. We know the topics in the table above, and two facts: in the paper of Lee, the e-mode threshold voltage is almost the same after heating, and the d-mode threshold voltage moves up. Both papers call their inverters stable. We have seen no inverter value and no figure.

## Order of the work

1. Commit this page.
2. Read the transistor figures, and the sizes and supply voltages of the inverters. A script hides the text about inverter results and leaves out the inverter figures.
3. Commit the transistor data and the new cards.
4. Commit the predictions, and any assumption about a size or a voltage that the paper does not state.
5. Read the inverter figures. After this step, change no card, no prediction, and no limit.

If we see an inverter value too early, we write it here and do not count it.

## Fit

- The fit uses only curves of single transistors from the same paper. The access resistances come from the paper if it gives them.
- MVSG 3.2.0 and the fit program stay the same. The swing follows the absolute temperature, as in round 2.
- A paper stays in the test if it has a transfer curve and output curves for both transistors at 25 °C, with numbers on the axes. Otherwise we drop it before step 5 and say so here.
- We report the fit error, also if it is larger than the 10 % of Gate 2. A poor fit is not a reason to drop a paper.

## Limits

They are the limits of tests A, B, and D.

| Quantity | Limit |
|---|---|
| Output low | 0.05 V |
| Switching point, noise margins | 0.19 V |
| Gain | 30 % |

- Output high does not count, because it is close to the supply voltage.
- A temperature counts if the paper has a transistor curve for it, or for a lower and a higher one, for both transistors. All other temperatures go into a separate table.
- **The test passes if at least 80 % of all counted values are inside their limits.** We also give the result of each paper alone.

## Two more results

They explain the test result. They never change the count above.

1. **Who makes the error?** We calculate the switching point and the output low from the published transistor curves alone, without a model. If this result misses the published inverter by more than the limit, the paper disagrees with itself. If only the model misses, the error is ours.
2. **Is a predicted range honest?** We simulate 200 pairs of transistors. The threshold voltages have a standard deviation of 0.094 V, and the currents have 8 %. Both numbers come from `yuan2022thesis`, Section 2.4, because no other source gives them. The range holds the middle 90 % of the results. We report how many published values are in the range, and how wide it is.

## Notes before the comparison

We wrote this section after we read the transistor figures, and before we read an inverter figure.

**What we saw too early.** Our script did not hide a few sentences of `wang2025trigate`. They give the power of the inverter, about 1.2 mW at 10 V, and its delays, 1.8 ns and 0.2 ns, with the rise and fall times. The text of `lee2023mishemt` says that the peak gain grows slowly with the temperature. None of these values counts in test E, and we did not use them for the cards.

**Both papers stay in the test.** Both have the transistor curves that the rules ask for. The table shows the error of the drain current in the on state.

| Card | Transistor | RMS error |
|---|---|---|
| `lee2023_e` | E-mode, 25 °C to 300 °C | 7 % |
| `lee2023_e_350C` | E-mode, 350 °C | 3 % |
| `lee2023_e_400C` | E-mode, 400 °C | 4 % |
| `lee2023_d` | D-mode, 25 °C to 300 °C | 18 % |
| `lee2023_d_350C` | D-mode, 350 °C | 6 % |
| `lee2023_d_400C` | D-mode, 400 °C | 5 % |
| `wang2025_e` | E-mode, 25 °C and 200 °C | 10 % |
| `wang2025_d` | D-mode, 25 °C | 28 % |

- **In both papers, the output curves and the transfer curves differ.** At the same bias and 25 °C, they give different currents. This does not prove that a result is wrong: different samples, heat, trapped charge, or our own reading can also cause it. `data/README.md` has the details. No card can follow both, and this causes most of the larger errors.
- **Cards for 350 °C and 400 °C.** The paper of Lee reports a change of the material above 300 °C, and the threshold voltage jumps. A model with a linear trend cannot follow it, so these two temperatures have their own cards. They use only transistor curves of that temperature.
- **D-mode transistor of Wang.** The paper has no hot curve of it, so the inverters above 25 °C do not count. For the separate table, the card takes the temperature trend of the e-mode transistor.

The predictions need these assumptions:

| Item | Value | Source |
|---|---|---|
| Lee, width ratio | 17.6:1 | Text. We assume 440 µm for the switch, as for the single transistor. |
| Lee, supply voltage | 2 V to 15 V | We have not found it in the text, so we predict many values. If it is another value, we simulate it with the same cards. |
| Wang, widths | 100 µm and 10 µm | Text |
| Wang, supply voltage | 10 V | Text |
| Gate of the load | Tied to the output | The papers call the circuit direct-coupled FET logic. |

**How we read the published values.** We read each value from the published transfer curve, in the same way as from the simulated curve. We use a number from the text only if the curve does not give it. Output low is the output voltage at an input equal to the supply voltage. If the published curve ends earlier, we compare both curves at its last input voltage.

**The calculation without a model.** `from_curves.csv` has two results, because of the disagreement above. The first uses the output curves, and it decides who makes the error. The second moves these curves so that they agree with the transfer curves.

## Predictions

`predicted.csv` has all values with their ranges, and `predicted_curves.csv` has the transfer curves. `predict_open_papers.py` makes both files. The table shows a supply voltage of 10 V.

| Inverter | Output low | Switching point | Gain | Noise margin, low | Noise margin, high |
|---|---|---|---|---|---|
| Lee, 25 °C | 0.47 V | 2.95 V | 6.3 | 0.33 V | 6.46 V |
| Lee, 200 °C | 0.44 V | 3.03 V | 5.8 | 0.55 V | 6.36 V |
| Lee, 300 °C | 0.42 V | 3.11 V | 5.8 | 0.71 V | 6.27 V |
| Lee, 400 °C | 0.47 V | 2.74 V | 7.9 | 0.55 V | 6.86 V |
| Wang, 25 °C | 0.07 V | 2.05 V | 27.0 | 1.24 V | 7.71 V |

## Results

2026-12-27. **Test E failed: 9 of 50 values are inside the limits.** The rules ask for 80 %. `compare_open_papers.py` compares the saved predictions with the measured curves, and `open_papers/results.csv` has every value. We changed no card, no prediction, and no limit after we read the inverter figures.

| Quantity | Lee, 25 °C to 400 °C | Wang, 25 °C | Largest error of Lee up to 200 °C |
|---|---|---|---|
| Output low | 0 of 9 | 0 of 1 | +0.12 V |
| Switching point | 0 of 9 | 0 of 1 | +0.36 V |
| Gain | 7 of 9 | 1 of 1 | 18 % |
| Noise margin, low | 1 of 9 | 0 of 1 | +0.50 V |
| Noise margin, high | 0 of 9 | 0 of 1 | −0.40 V |
| All | 8 of 45 | 1 of 5 | |

The supply voltage of Lee is 5 V. Its figure gives it, and `predicted.csv` has this value.

| Inverter at 25 °C | Published | Predicted | From the output curves, no model | From the moved curves, no model |
|---|---|---|---|---|
| Lee, switching point | 2.09 V | 2.34 V | 2.43 V | 2.11 V |
| Lee, output low | 0.54 V | 0.66 V | 0.74 V | 0.66 V |
| Wang, switching point | 2.72 V | 2.05 V | 2.07 V | 1.98 V |
| Wang, output low | 0.18 V | 0.07 V | 0.11 V | 0.08 V |

### Who makes the error?

**In all 20 cases that we can check, the paper disagrees with itself.** The model misses the 10 switching points and the 10 values of output low. The published output curves miss all 20 too, without any model. So a better model that follows these output curves cannot get these values right.

- **The model follows the transistors for the switching point.** It is within 0.19 V of the calculation without a model in 8 of 10 cases. For the output low, it is within 0.05 V in only 1 of 10 cases, so there the model or our calculation adds an error of its own.
- **Lee, up to 200 °C.** If we move the output curves so that they agree with the transfer curve, the switching point is correct within 0.11 V at 25 °C to 200 °C. This moves the switching point by about 0.3 V. A charge in the gate insulator, which depends on the measurement before, can cause such a shift. We did not test this.
- **Lee, above 200 °C.** The e-mode threshold voltage of the single transistor rises, by 1.6 V at 350 °C. The switching point of the inverter falls from 2.09 V at 25 °C to 1.88 V at 300 °C and 1.93 V at 350 °C. The two samples react differently to heat.
- **Wang.** The switching point is 0.7 V higher than all our calculations. The published power, 1.2 mW at 10 V, also needs a much smaller load current than the 1.3 mA of the published load transistor. The transistors in the inverter are probably different from the single ones, but the paper does not say so.

### Was the predicted range honest?

**No.** The range should hold 90 % of the values. It holds 7 of 50. For Lee, it is 0.29 V wide for the switching point, and 0.20 V for the output low. The spread of one wafer from another laboratory is much too small to describe the difference between a single transistor and an inverter in these papers.

### Notes on the reading

- **Gain of Wang.** One pixel of the figure is 0.02 V, so the slope between two points has no meaning. We take the mean slope between outputs of 3 V and 6.5 V. We chose this after we saw the curve. Without this value, the result is 8 of 49.
- **Noise margins of Wang.** The curve gives 1.60 V and 6.79 V, and the text gives 1.84 V and 7.01 V. The prediction misses both.
- **Hot inverters of Wang.** They do not count. The switching point is 0.6 V to 0.7 V too low at all temperatures. The trend is correct in sign: +0.16 V in the paper from 25 °C to 250 °C, and +0.25 V in the model.
- **Simulators.** ngspice made all the predictions. A check in Xyce at 25 °C gives the same transfer curves for both inverters.

## What this means

- In tests D and E, the published curves of single transistors are not enough to predict the published inverter within 0.19 V, whatever the model is.
- The next test needs a source that measures the transistors and the circuit on the same chip, with the same sweep. A paper that gives only typical transistors cannot tell a good model from a bad one.
- A simple check comes first: do the published transistors give the published inverter without a model? A paper that fails this check cannot test a model.
