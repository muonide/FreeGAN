# Corners

A real process does not make all transistors equal. A corner is a pair of cards for an extreme chip. A circuit that works in all corners probably works on every chip.

| Corner | E-mode switch | D-mode load |
|---|---|---|
| `tt` | Typical | Typical |
| `ff` | Fast | Fast |
| `ss` | Slow | Slow |
| `fs` | Fast | Slow |
| `sf` | Slow | Fast |

A fast transistor has a lower threshold voltage and more current.

## Use a corner

`models/cards/ngspice/corners.lib` and `models/cards/xyce/corners.lib` have one section for each corner. The names of the transistors stay the same.

```spice
.lib models/cards/ngspice/corners.lib sf
```

For an inverter, `sf` gives the highest output low, and `ss` gives the longest delay.

## Where the numbers come from

`yuan2022thesis` measured 192 e-mode HEMTs on a sample of 1.2 cm × 1.2 cm. The threshold voltage was 1.35 V ± 0.094 V, and the largest drain current was 490 mA/mm ± 40 mA/mm. We read "±" as one standard deviation, and set the corners at three standard deviations.

| Device | Threshold voltage | Scale of the mobility and velocity | Largest current of `hemt_e` |
|---|---|---|---|
| Fast | −0.28 V | 1.21 | +24 % |
| Slow | +0.28 V | 0.79 | −24 % |

The scale also divides the contact and sheet resistances. `make_corners.py` finds it so that the largest current changes by the wanted amount.

## What is not known

- **The d-mode spread is an assumption.** No public source gives it. The d-mode HEMT gets the same shift and scale as the e-mode HEMT. For a threshold voltage near −1 V, a shift of 0.28 V changes the load current a lot.
- **One small sample is not a process.** The spread from wafer to wafer is probably larger.
- **The capacitances do not change.** They have no data, so a spread would be a guess on top of an assumption.

## Make the corners again

Run these commands in the [FreeGaN container](../../docker/README.md), after a new fit:

```bash
models/mvsg/build.sh /tmp/mvsg
models/corners/make_corners.py /tmp/mvsg
tests/models/run_cards.py /tmp/mvsg --corners
```
