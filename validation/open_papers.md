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
