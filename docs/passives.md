# Resistor, capacitor, and bond pad

**Status:** Draft. Most of the values on this page are assumptions, because we found few public numbers.

| Device | What it is | Value | Highest voltage |
|---|---|---|---|
| `res_2deg` | A strip of 2DEG between two ohmic contacts | 460 Ω/sq at 25 °C | 0.1 V for each µm of length |
| `cap_mim` | Metal1, a thin silicon nitride, and a top plate | 0.3 fF/µm² | 24 V |
| `pad` | All metals of the chip under a hole in the top oxide | Not a device | Not set |

The [low-pass filter](../examples/rc_filter/README.md) uses all three.

## Choose the sizes

**Resistor.** The two contacts add a fixed part:

```text
R = 460 Ω × l / w + 920 Ω·µm / w
```

For example, `w` = 5 µm and `l` = 106.7 µm give 10 kΩ. The contacts are 184 Ω of it.

- Make the resistor long enough for its voltage. A resistor for 5 V needs `l` = 50 µm or more.
- Do not use it where the value must stay constant with temperature. At 150 °C, the model gives 2.1 times the value at 25 °C.
- For a load that uses less area, use a d-mode transistor with its gate connected to its source, as in the inverter.

**Capacitor.** The capacitance is 0.3 fF/µm² × `w` × `l`. For example, 57.5 µm × 58 µm gives 1 pF.

- Connect the bottom plate to ground or to a supply, if you can. It has a capacitance to the substrate of about 6 % of the main value.

**Pad.** Use the default size of 80 µm. Add its capacitance to your simulation: a pad of 90 µm × 90 µm has 0.14 pF to the substrate.

- The pad has no protection against static discharge. The kit has no protection circuit yet.

## Use them in a simulation

```spice
.include models/cards/ngspice/passives.lib
X1 one other bulk res_2deg w=5u l=50u
X2 top bottom bulk cap_mim w=20u l=20u
```

The cards include the capacitance to the substrate. In ngspice, `.option warn=1` prints a warning above the voltage limits. An AC simulation alone does not check them, so also run `op` or a transient simulation.

## Where the values come from

| Value | Source | How sure is it |
|---|---|---|
| Sheet resistance, 460 Ω/sq | `yuan2022thesis`, Section 2.2 | Published for this process |
| Contact resistance, 0.46 Ω·mm | `yuan2022thesis` | Published for this process |
| Growth of the resistance with temperature, exponent 2.115 | The `hemt_e` card, which has the same 2DEG | Uncertain. `wu2024algan` gives 1.56 for another channel. The contacts stay constant in the model. |
| Highest field of the resistor, 0.1 V/µm | None | **Assumed.** It gives 217 mA/mm, near the current of `hemt_e` at 5 V. A higher field heats the resistor, and then its resistance grows. The model does not have this effect. |
| Nitride of the capacitor, 200 nm | `demirtas2009mim` has 400 nm | **Assumed.** 400 nm and a top plate do not fit into the 500 nm of oxide between metal1 and metal2. |
| Capacitance, 0.3 fF/µm² | `demirtas2009mim`, 0.15 fF/µm² for 400 nm | **Depends on the assumed thickness.** The paper prints 150 fF/µm², which is not possible for this thickness. We read it as 150 pF/mm². |
| Highest voltage of the capacitor, 24 V | `demirtas2009mim`, 48 V for 400 nm | **Depends on the assumed thickness.** It is the same electric field. The paper estimates a lifetime of 1.48 × 10¹⁰ hours at 125 °C, for a small capacitor. |
| Capacitance to the substrate | Thicknesses in `params/metal_stack.yaml` | Calculated, not measured |
| Pad opening of 80 µm, and all the pad rules | `yuan2022thesis` has a bond wire of 25.4 µm | **Assumed** |

`params/passives.yaml` and `params/design_rules.yaml` hold the values.

## What is missing

- Corners, and the mismatch between two equal devices.
- The change of the resistance with voltage, and the heat of the resistor.
- A thin-film resistor, which would change less with temperature. We found no public value.
- The wire extraction does not support a layout with these devices yet.
- Pads for 100 V. The rules between pads do not depend on the voltage.
