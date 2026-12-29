# The 100 V power transistor

**Status:** Draft. The owner chose the data on 2026-12-27.

`hemt_p` is an e-mode power HEMT for 100 V. It is the switch for a small power converter. It has a model card, a Pcell, design rules for 100 V, and an LVS check.

## Where the numbers come from

No public source that we found has the curves of a 100 V transistor with a known layout. So the card starts from a 200 V transistor of one laboratory, imec, and shortens its drain region:

| Part of the card | Source |
|---|---|
| Current and threshold voltage | Curves of the 200 V transistor at 25 °C, for gate voltages of 3 V to 6 V, `imec2020ganic` |
| Temperature and gate current | Curves of the same transistor at 25 °C to 150 °C, for a gate voltage of 7 V, `you2019mvsg`, Figs. 2(c) and 2(d) |
| Capacitances against drain voltage | Curves of the same transistor, `you2019mvsg`, Fig. 3 |
| Charge of the gate | Measured charge of a 100 V transistor, `hirata2026gate`, Fig. 3(a). We use only the ratio of two slopes, because the paper does not give the width. |
| Lengths of the 100 V transistor | `yamashita2018driver`, Table I: gate 1.3 µm, gate to source 0.75 µm, and gate to drain 4 µm |

The model fit does not use the published on-resistance of the 100 V transistor, its rise with temperature in the data sheets, the curves of the transistor in `yamashita2018driver`, or the data sheet of the commercial part. They are checks. [models/fit/README.md](../models/fit/README.md#the-100-v-power-transistor) gives the errors of the fit.

## Why the card changed on 2026-12-28

The first card had a threshold voltage of 3.8 V. It came from a small low-voltage transistor in `you2019mvsg`, Fig. 4. That transistor is not typical of the power transistors:

| Source | Threshold voltage |
|---|---|
| `imec2020ganic`, 200 V transistor | 2.3 V |
| `hirata2026gate`, 100 V transistor | 2.35 V |
| `imec2025brochure`, 100 V transistor | 2.5 V, from 2.1 V to 2.9 V |
| `you2019mvsg`, low-voltage transistor | 3.8 V |

The data sheet `imec2020ganic` has the output curves that the paper does not have. Its curve at a gate voltage of 7 V agrees with that of the paper within 2 %, so both show the same transistor. With these curves, the fit no longer needs the low-voltage transistor. The current of the 200 V transistor was up to 33 % too low at 150 °C. Now no output curve has an error of more than 5 % (RMS).

## Results

The values are for 1 mm of gate width at 25 °C. The last two rows use the on-resistance of `hemt_p` at a gate voltage of 7 V, and that of the commercial part at 5 V.

| Quantity | `hemt_p` | Published | Source |
|---|---|---|---|
| On-resistance, 100 V, VGS = 7 V | 5.10 Ω·mm | 4.69 Ω·mm | `yamashita2018driver`. It does not state the gate voltage. |
| On-resistance, 200 V, VGS = 7 V | 5.84 Ω·mm | 5.76 Ω·mm | `imec2020ganic`. The fit uses the curves of this transistor. |
| On-resistance at 150 °C, divided by the value at 25 °C, 100 V | 1.84 | 1.94 | `imec2025brochure` |
| Current of a 150 mm transistor, VGS = 3 V to 5 V, VDS = 5 V | 3.6 A to 19.8 A | 3.1 A to 19.3 A | `yamashita2018driver`, Fig. 8. The model is 3 % to 16 % higher. |
| Gate charge: slope above the threshold voltage, divided by the slope below it | 1.91 | 2.01 | `hirata2026gate`. It sets `cg`, so it is not a free check. |
| On-resistance, 100 V, VGS = 5 V | 6.86 Ω·mm | None found | |
| On-resistance, 100 V, VGS = 7 V, newer process | 5.10 Ω·mm | 3.5 Ω·mm | `imec2025brochure` |
| Input capacitance at 20 V, newer process | **1.74 pF/mm** | **0.52 pF/mm** | `imec2025brochure` |
| On-resistance × output charge at 50 V | 377 mΩ·nC | 242 mΩ·nC | `epc2036datasheet`, typical values |
| On-resistance × input capacitance at 50 V | 7.8 Ω·pF | 4.7 Ω·pF | `epc2036datasheet`, typical values |

The commercial part is 1.6 and 1.7 times better in the last two rows. We think that this is credible, because the part is a finished product and the model describes a research process.

The brochure describes a newer process of the same laboratory, without curves. Its input capacitance is only a third of the model value, which follows the curves of 2019. So the model probably needs more gate charge, and switches more slowly, than a modern transistor.

## How to use it

```spice
.include models/cards/ngspice/hemt_p.lib
X1 drain gate source bulk hemt_p w=70m nf=70
```

- **Drive the gate with 6 V to 7 V, if you can.** The threshold voltage is 2.3 V. At 5 V, the on-resistance is 35 % higher than at 7 V, and the largest current is only half as high. The curves go up to a gate voltage of 7 V.
- **Do not go above 7 V.** `millesimo2021tdgb` gives this value for p-GaN gates of the same laboratory, for a life of 10 years at 150 °C. No source gives a limit for the 100 V transistor itself.
- **Use other settings in ngspice.** The absolute limits for logic are too small for the charge of a power transistor. `tests/models/run_power.py` has settings that work: `method=gear reltol=3e-4 abstol=1e-8 vntol=1e-5 chgtol=1e-13 gmin=1e-10`.

`tests/models/run_power.py` switches 50 V and 100 V with a 70 mm transistor at −40 °C, 25 °C, and 150 °C. All 12 tests pass in both simulators, and the switching energies agree within 2 %. In ngspice, we also ran 108 cases with other widths, edges, and gate voltages. All of them finished.

## Layout

The Pcell `hemt_p` in `pcells/freegan_pcells.py` draws the transistor. The marker `voltage_class` makes it a power HEMT for the DRC and LVS decks. [design_rules.md](design_rules.md#power-transistors) has the rules.

**The metal wires add a lot of resistance.** The model card ends at the contacts, so it does not include them. Only metal1 has a thickness in the kit that a power transistor can use now, 0.21 Ω/sq. `libs/power/metal.py --table` calculates the network of the fingers and the bars with this value. All these transistors have 20 fingers and bars of 20 µm:

| Finger width | Total width | On-resistance from the model | Both bars with a wide connection | Source bar at one end | Both bars at one end |
|---|---|---|---|---|---|
| 25 µm | 0.5 mm | 10.2 Ω | + 3 % | + 8 % | + 13 % |
| 50 µm | 1 mm | 5.1 Ω | + 9 % | + 19 % | + 29 % |
| 100 µm | 2 mm | 2.55 Ω | + 31 % | + 51 % | + 70 % |

A wide connection goes along the complete bar, for example a bond pad on the bar.

So this layout is good for a transistor of about 1 mm. The published 70 mm transistor needs the thick upper metals. They have layer numbers, but no rules yet.

**The circuit simulations include the metal of the 1 mm transistor.** The subcircuit `hemt_p_wires` in `libs/power/hemt_p_wires.cir` has the transistor, 0.24 Ω in the drain, and 0.76 Ω in the source. These values are for the [power stage](../libs/power/README.md): the source current leaves at one end of its bar, and the drain has a wide connection. The [gate driver](../libs/power/README.md), the [boost converter](../examples/boost/README.md), and Labs D and E use it. The model card alone, `hemt_p.lib`, still has no metal. For another size or connection, change `libs/power/metal.py`.

- **Two resistors are enough.** We compared them with a transistor in 60 parts, with the metal between the parts. The currents agree within 1 %, from 0.3 V to 5 V at the drain.
- **The source part matters more.** Its voltage also lowers the gate voltage inside the transistor.
- **The metal gets worse with heat.** Pure gold has 38 % more resistance at 127 °C than at 25 °C (`matula1979resistivity`). The measured film has twice the resistance of pure gold. We assume that defects cause the difference, and that their part stays constant. The film then has 20 % more at 127 °C.
- **This can count some metal twice.** The published on-resistance comes from complete transistors with their own thick metal, and no source gives its share. So the total here is rather too high than too low.

The Pcell draws no field plates. The capacitances of the model come from a transistor with field plates.

## What it leaves out

- **Trapping.** After a high drain voltage, the on-resistance of a real transistor is higher for some time. The model does not have this effect, so the conduction loss in a converter is too low. `imec2025brochure` states an increase below 25 %. Use this value as a margin.
- **Breakdown.** The model accepts any drain voltage. 100 V is the published breakdown voltage of the transistor and not a safe rating, so keep a margin.
- **Leakage at a high voltage.** No curve is available. Do not use the off current.
- **Heat.** The thermal resistance comes from the fall of the current at a high power in DC curves of the 200 V transistor. The heat capacitance is an assumption. A package has other values.
- **Temperature above 25 °C at a low gate voltage.** All the hot curves have a gate voltage of 7 V. The shift of the threshold voltage with temperature comes from the low-voltage transistor. Nothing comes from curves below 25 °C.
- **Small currents.** Below the threshold voltage, the current of the model falls faster than the published one. At 10 µA/mm, the gate voltage is 1.7 V, and the data sheet gives 1.3 V.
- **Gate charge while the drain switches.** `hirata2026gate` shows that MVSG gives about 17 % too much gate charge in a real switching edge, although it follows the small-signal capacitances. So the edges of the model are probably too slow.
- **Capacitance at other drain lengths.** The capacitances come from the 200 V transistor. The card keeps them, although the 100 V transistor has a shorter drain region and can have other field plates.
- **Field plates as transistors.** MVSG can model each field plate as a small transistor. In our test, this gave an on-resistance 50 % too high and missed the gate-to-drain capacitance by 60 %. The card uses the fringing capacitances of MVSG, which change with voltage.

## It does not come from the process of the logic pair

The logic HEMTs come from another laboratory, with a threshold voltage of 1.4 V and a gate length of 2 µm. A chip that has `hemt_p` beside `hemt_e` and `hemt_d` is therefore an assumption of FreeGAN. No public source shows this combination. [The gate driver](../libs/power/README.md) in `libs/power/` uses the logic transistors with a supply of 6.5 V, because 5 V is not enough for `hemt_p`. [The boost converter](../examples/boost/README.md) adds the control logic.

## Test against published circuits

Both papers have measured circuits. The fit does not use them, so the kit could predict them first. [Prediction test F](../validation/gate_driver.md) failed: 3 of 7 values are inside the limits. Do not fit the card to these circuits, because the test then loses its meaning.

Fig. 11 of `you2019mvsg` is still unopened. It is a half-bridge, and the paper does not give the sizes of its transistors.
