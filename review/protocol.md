# Review protocol: do published GaN circuits agree with their own transistors?

We wrote this page on 2026-12-27, before the search. The Git history shows the order. Section 9 lists every later change.

## 1. Questions

1. How often do the numbers in one open paper on GaN transistors and circuits agree with each other?
2. Which data are sound enough to fit an open PDK, and which are sound enough to test it?

A mismatch does not prove that a result is wrong. Different samples, self-heating, trapping, pulsed or DC measurement, the definition of the threshold voltage, and our own reading can cause one. We describe the numbers, and not the work of the authors.

## 2. What we knew before

The project has already read four sources: `jia2021inverter`, `yuan2022thesis`, `lee2023mishemt`, and `wang2025trigate`. Three of them failed at least one check. They gave the idea for this review, so they can bias the answer. **We count them in a separate row**, and the main result uses only the other papers.

## 3. Search

| Source | Use |
|---|---|
| OpenAlex | Main search, in titles and abstracts |
| Crossref | Second search, in the bibliographic fields, to find what OpenAlex misses |
| References and citations | One round, forward and backward, from each included paper, through OpenAlex |
| Reviews | The reference list of the review arXiv 2607.05314, if OpenAlex has it |

- A record needs a term for the material, a term for the transistor, and a term for the circuit. `search.py` has the exact terms.
- There is no limit on the year. The language is English.
- The script stores the date, each query, and the number of records at each step.

## 4. Selection

A paper is included if all the answers are yes:

1. Does it report measured GaN transistors with a lateral channel? P-channel GaN transistors count.
2. Does it report a measured logic circuit of these transistors on one chip: an inverter, a ring oscillator, a logic gate, or a flip-flop? Half-bridges, amplifiers, and circuits with a silicon transistor do not count.
3. Is there a legal open copy that anyone can read?

Then each included paper gets a level:

| Level | What the paper has |
|---|---|
| A | Output curves of the switch and of the load, and an inverter transfer curve at the same temperature. We can calculate the circuit from the transistors. |
| B | Less than level A, but at least two numbers that must agree |
| C | Nothing that we can check |

A paper that seems open but that we cannot download is listed as **not read**. A paper without an open copy is listed as **closed**. We do not count either of them as consistent or inconsistent. For closed papers, we use only the abstract in OpenAlex, and only for check 6.

## 5. Papers that we set aside

Reading a circuit result ends its use as a blind test. Before we read circuit data, we look only at the title, the figure captions, and the methods of each level A paper. If a paper says that the transistors and the circuit are on the same chip or wafer, with stated widths and supply voltage, we can set it aside. **We set aside the best one or two such papers, and we do not read their circuit figures.** `set_aside.md` records what we saw. The results give the number of these papers, because leaving out good papers makes the open literature look worse.

## 6. Checks

No check uses a transistor model.

| No. | Check | Two numbers that must agree |
|---|---|---|
| 1 | Switching point | Input voltage where output and input are equal: from the output curves of both transistors, and from the inverter figure |
| 2 | Output low | The same, at an input equal to the supply voltage |
| 3 | Output and transfer curves | Drain current of one transistor at the same bias in both figures |
| 4 | Threshold voltage | The value in the text, and the value from the curve with the definition that the paper gives. Without a definition, we report linear extrapolation and do not judge. |
| 5 | Text and figure | Any value that the text and a figure both give, such as the maximum current, the swing, the gain, or the noise margins |
| 6 | Ring oscillator | Delay per stage = 1 / (2 × stages × frequency), and power-delay product = power × delay |

- For checks 1 and 2, we use the measured load curve at a gate voltage of 0 V, and scale it with the width ratio of the paper. Between two gate voltages, we interpolate the current of the switch.
- If the paper does not give the widths or the supply voltage, checks 1 and 2 cannot be done.

## 7. Reading error

- We read each curve at the points that the calculation needs. The error of one reading is at least one line width of the figure.
- We read a sample of the points a second time, from a new image and with a new axis calibration. The difference gives the measured reading error.
- For checks 1 and 2, we repeat the calculation 500 times with random errors of this size. This gives a 95 % interval.
- We test the calculation on artificial transistors with a known answer.

## 8. Result of a check

| Result | Meaning |
|---|---|
| Agrees | The difference is inside the 95 % reading interval, or inside the limit |
| Differs | The difference is outside both |
| Not possible | The paper does not give the numbers |

The limits are 0.19 V for the switching point and 0.05 V for output low, as in the earlier tests. For the other checks, the limit is 10 %. For a threshold voltage, it is 0.19 V. Supply voltages differ between papers, so we also give the difference as a part of the supply voltage.

For each check that differs, we name the causes that the paper itself makes possible. We do not guess at a cause without a sign of it in the paper.

A source is **sound for a test** if it is level A, the transistors and the circuit are from one wafer, and checks 1 to 3 agree. A source is **sound for a fit** if check 3 agrees. Everything else is usable only with a stated warning.

## 9. Changes after the start

All changes are from 2026-12-27.

| Change | When and why |
|---|---|
| One thesis chapter is set aside, not two papers. | After screening. No second open paper had enough data. |
| The word filter also accepts "logic" and "CMOS" as a word for the transistor. | After the first search. The filter had removed papers on complementary logic. It added 12 records and no new candidate. |
| Between two gate voltages, the current of the switch follows the shape of the published transfer curve, and not a straight line. | After we read `chen2026cmoshemt`. On artificial transistors, the straight line moves the switching point by 0.24 V on average, which is more than the limit. `checks_inverter.csv` also has the results of the straight line and of a smooth curve. |
| If a paper has no output curves of the switch, the switching point can come from its transfer curve. The paper stays at level B. | After we read `nagy2017inverter`. |
| Check 2 needs a point of the output curve at or below 0.6 V. | After the first run. Without such a point, the output low comes from our interpolation, and not from the paper. |
| Check 3 counts gate voltages with at least 10 % of the largest current, and judges the median difference. | After the first look at the data. The protocol did not say how to join several gate voltages. |
| The Monte Carlo runs use an error of 0.5 % of each axis. | The second reading gave 0.05 % for eight curves with vector graphics. We kept the larger value for the older figures and for images. |
| An older transfer curve that starts at a large current gets an extension. The square root of the current then falls in a straight line. | After the first run, for `jia2021inverter`. The column `note` marks these rows. |
| The review also reports the load current that the NAND gates of `zhu2023nand` ask for, without a judgment. | After we read the paper. It has no curve of the load, so checks 1 and 2 are not possible. |
