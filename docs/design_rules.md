# Design rules

**Status:** Draft for the v0.1 logic slice.

These rules are for the two logic HEMTs, the 100 V power HEMT, the resistor, the capacitor, the bond pad, and the four metals with their vias. They belong to a predictive process. They are not the rules of a real fab.

`tech/drc/freegan.drc` checks the rules. `params/design_rules.yaml` holds the values, with the source and the reason of each one. A test checks that the deck, this page, and the parameter file agree.

## Process steps

The steps follow the published process of the two transistors, `yuan2022thesis`, Section 2.2.

| Step | Layer | What it does |
|---|---|---|
| 1 | `active` | A mesa etch removes the 2DEG everywhere else. |
| 2 | `gate_e` | One mask etches the tungsten gate metal and the p-GaN under it. Outside this layer, all p-GaN is gone. |
| 3 | `ohmic` | Metal makes the source and drain contacts to the 2DEG. An 800 °C anneal follows. |
| 4 | `gate_d` | A Schottky metal lies directly on the AlGaN barrier. |
| 5 | `contact`, `metal1` | An oxide, contacts to the ohmic metal and the gates, and the first metal. |
| 6 | `mim_top` | For capacitors only: a thin silicon nitride and a top plate on `metal1`. This step is an assumption. |
| 7 | `via1`, `metal2` | An oxide, vias, and the second metal. |
| 8 | `via2`, `metal3` | An oxide, vias, and the third metal. Only for a chip with four metals. |
| 9 | `via3`, `metal4` | An oxide, vias, and the fourth metal, which is thick. Only for a chip with four metals. |
| 10 | `pad_opening` | An oxide on top, with holes for the bond wires. |

A chip has two metals or four. The published process has two, so metal3 and metal4 are assumptions. [Decision 0007](decisions/0007-metal3-and-metal4.md) explains them.

FreeGAN differs from the published process in two points:

- **The mesa etch comes first.** The published process etches the mesa after the ohmic metal. FreeGAN etches it first, so that a gate line can cross the edge of the mesa.
- **The d-mode gate has its own layer.** In the published process, one metal is both the d-mode gate and the first wiring layer. A separate layer keeps metal1 off the AlGaN, so wires can cross a transistor.

The gate layer makes the difference between the two transistors. A `gate_e` line on `active` is an e-mode HEMT. A `gate_d` line on `active` is a d-mode HEMT. No other marker is necessary for logic. The marker `voltage_class` makes an e-mode HEMT a power HEMT, `hemt_p`. The published power HEMT also has another threshold voltage. The layers do not show how a process makes both on one chip.

A resistor needs the marker `resistor_mark`, because it is an `active` area without a gate. The drain needs a marker, `drain_mark`, because the source and the drain look the same.

## Where the values come from

No public source gives a complete set of design rules for GaN logic. FreeGAN derives the values from a few public numbers and rounds them.

| Input | Value | Source |
|---|---|---|
| Smallest line | 0.44 µm, rounded up to 0.5 µm | Rayleigh criterion with i-line light, `mack2007lithography` |
| Overlay limit between two layers | 0.2 µm | GaAs production, `wang2021overlay` |
| Transfer length of the ohmic contact | 1 µm | Contact and sheet resistance, `yuan2022thesis` |
| Field that isolation can hold | 90 V/µm | Implanted gap, `lo2010isolation` |
| Bond wire | 25.4 µm of gold | `yuan2022thesis` |
| Smallest gate spacings in public devices | 1.0 µm and 1.5 µm | `jia2021inverter`, `zhai2025lowvoltage` |

The smallest line is an estimate. It depends on an assumed lens (NA = 0.5) and process (k1 = 0.6).

## Rules

All values are in µm. A rule without a value has a dash.

### Layers and grid

| ID | Rule | Value |
|---|---|---|
| LM.1 | Shapes are only on layers with the status `used` in `tech/layermap.csv`. | — |
| GR.1 | All points are on this grid. | 0.05 |
| GR.2 | All angles are multiples of 45°. | — |

### Active area

| ID | Rule | Value |
|---|---|---|
| AA.1 | Smallest width of `active` | 2.0 |
| AA.2 | Smallest space between `active` areas | 2.0 |

### Gates

`gate_e` and `gate_d` have the same rules, with the letters GE and GD.

| ID | Rule | Value |
|---|---|---|
| GE.1 | Smallest width of `gate_e` | 0.5 |
| GE.2 | Smallest space between `gate_e` shapes | 0.5 |
| GE.3 | Smallest extension of `gate_e` past `active` | 0.5 |
| GE.4 | Smallest space from `gate_e` to an `active` area that it does not cross | 0.3 |
| GD.1 | Smallest width of `gate_d` | 0.5 |
| GD.2 | Smallest space between `gate_d` shapes | 0.5 |
| GD.3 | Smallest extension of `gate_d` past `active` | 0.5 |
| GD.4 | Smallest space from `gate_d` to an `active` area that it does not cross | 0.3 |
| GG.1 | Smallest space between `gate_e` and `gate_d` | 0.5 |

### Ohmic metal

| ID | Rule | Value |
|---|---|---|
| OH.1 | Smallest width of `ohmic` on `active` | 2.0 |
| OH.2 | Smallest space between `ohmic` shapes | 1.0 |
| OH.3 | Smallest extension of `ohmic` past `active` | 0.3 |

### Transistors

| ID | Rule | Value |
|---|---|---|
| GO.1 | Smallest space from a gate to `ohmic` | 1.0 |
| GO.2 | Smallest space from a gate to the `ohmic` of a drain, for the 15 V class | 1.5 |
| HM.1 | A gate splits `active` into two sides. | — |
| HM.2 | One side of each gate is a drain, and the other side is a source. | — |
| HM.3 | `drain_mark` covers exactly the part of an `ohmic` shape that is on `active`. | — |
| HM.4 | `active` on each side of a gate has an ohmic contact. | — |

### Power transistors

The marker `voltage_class` makes a transistor a `hemt_p` for 100 V. GO.1 and GO.2 do not apply there.

| ID | Rule | Value |
|---|---|---|
| HV.1 | Smallest space from a gate to `ohmic` | 0.75 |
| HV.2 | Smallest space from a gate to the `ohmic` of a drain | 4.0 |
| HV.3 | `voltage_class` covers each `active` area completely, or does not touch it. | — |
| HV.4 | There is no `gate_d` in a power transistor. | — |
| HV.5 | Smallest space from the `active` area of a power transistor to other `active` areas | 13.5 |
| HV.6 | Smallest space from the drain metal of a power transistor to other metal on the same layer, and from its `metal1` to a gate | 4.0 |

### Resistor, capacitor, and bond pad

No public source gives these rules. Most of the values are assumptions. `params/design_rules.yaml` gives the reason for each one.

| ID | Rule | Value |
|---|---|---|
| RS.1 | `resistor_mark` covers each `active` area completely, or does not touch it. | — |
| RS.2 | There is no gate on a resistor. | — |
| RS.3 | A resistor is a rectangle with one `ohmic` contact at each end. | — |
| MI.1 | Smallest width of `mim_top` | 5.0 |
| MI.2 | Smallest space between `mim_top` shapes | 1.0 |
| MI.3 | Smallest enclosure of `mim_top` by `metal1` | 0.5 |
| MI.4 | Smallest enclosure of `via1` by `mim_top` | 0.5 |
| MI.5 | Smallest space from a `via1` that is not on `mim_top` to `mim_top` | 0.5 |
| MI.6 | `mim_top` is a rectangle. | — |
| PD.1 | Smallest width of `pad_opening` | 80.0 |
| PD.2 | Smallest enclosure of `pad_opening` by the top metal: `metal4`, or `metal2` in a chip with two metals | 5.0 |
| PD.3 | Smallest space between `pad_opening` shapes | 40.0 |
| PD.4 | Smallest space from `pad_opening` to `active` | 10.0 |

### Contact and via

| ID | Rule | Value |
|---|---|---|
| CO.1 | Width and length of each `contact` | 0.5 |
| CO.2 | Smallest space between `contact` holes | 0.5 |
| CO.3 | Smallest enclosure of `contact` by `ohmic` | 0.3 |
| CO.4 | Smallest enclosure of `contact` by a gate | 0.3 |
| CO.5 | Each `contact` is on `ohmic` or on a gate. | — |
| CO.6 | Smallest space from a `contact` on a gate to `active` | 0.3 |
| V1.1 | Width and length of each `via1` | 0.5 |
| V1.2 | Smallest space between `via1` holes | 0.5 |
| V1.3 | Smallest enclosure of `via1` by `metal1` | 0.3 |
| V2.1 | Width and length of each `via2` | 0.5 |
| V2.2 | Smallest space between `via2` holes | 0.5 |
| V2.3 | Smallest enclosure of `via2` by `metal2` | 0.3 |
| V3.1 | Width and length of each `via3` | 0.5 |
| V3.2 | Smallest space between `via3` holes | 0.5 |
| V3.3 | Smallest enclosure of `via3` by `metal3` | 0.3 |

A via can stand on another via, or on a contact.

### Metal

| ID | Rule | Value |
|---|---|---|
| M1.1 | Smallest width of `metal1` | 0.5 |
| M1.2 | Smallest space between `metal1` shapes | 0.5 |
| M1.3 | Smallest enclosure of `contact` by `metal1` | 0.3 |
| M2.1 | Smallest width of `metal2` | 0.5 |
| M2.2 | Smallest space between `metal2` shapes | 0.5 |
| M2.3 | Smallest enclosure of `via1` by `metal2` | 0.3 |
| M3.1 | Smallest width of `metal3` | 0.5 |
| M3.2 | Smallest space between `metal3` shapes | 0.5 |
| M3.3 | Smallest enclosure of `via2` by `metal3` | 0.3 |
| M4.1 | Smallest width of `metal4` | 1.0 |
| M4.2 | Smallest space between `metal4` shapes | 1.0 |
| M4.3 | Smallest enclosure of `via3` by `metal4` | 0.3 |

### Range of the model fit

These rules are warnings. The layout is legal, but the simulation is not reliable. The models are fitted to transistors with one gate length and one set of spacings.

| ID | Rule | Value |
|---|---|---|
| FIT.1 | The gate length has this value. | 2.0 |
| FIT.2 | The gate-to-source and gate-to-drain spacings have this value. | 2.0 |
| FIT.3 | A finger is not narrower than this value. | 6.0 |
| FIT.4 | The gate length of a power transistor has this value. | 1.3 |
| FIT.5 | The gate-to-source spacing of a power transistor has this value. | 0.75 |
| FIT.6 | The gate-to-drain spacing of a power transistor has this value. | 4.0 |

## Not covered yet

- **Current density.** The deck does not check if a wire is wide enough for its current.
- **Metal density.** There are no fill rules yet.
- **Other devices.** The layer map reserves numbers for field plates, the thin-film resistor, the Schottky diode, and the RDL. They have no rules.
- **Voltages on the resistor and the capacitor.** The rules do not know the voltage of a net. LVS reports a resistor or a capacitor on the drain net of a `hemt_p`.
- **Higher voltages.** The HV rules find the drain metal only through its contact. They follow the net straight up through the vias, but not from one transistor to the next. LVS follows it, and reports a logic transistor on this net. The rules do not check the oxide between two metals. There is no rule above 100 V.
