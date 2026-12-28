# Model cards

`models/fit/fit.py` makes the logic cards, `models/fit/fit_power.py` makes `hemt_p`, and `models/corners/make_corners.py` makes `corners.lib`. Do not edit these files. [models/fit/README.md](../fit/README.md) gives the errors and the limits.

| Card | Device | Gate length | Threshold voltage | Use |
|---|---|---|---|---|
| `hemt_e` | E-mode HEMT, from `yuan2022_e` | 2 µm | 1.75 V | Logic of v0.1 |
| `hemt_d` | D-mode HEMT, from `yuan2022_d` | 2 µm | −0.81 V | Logic of v0.1 |
| `jia2021_e` | E-mode HEMT | 1.8 µm | 1.33 V | Prediction test |
| `jia2021_d` | D-mode HEMT | 1.5 µm | −13.61 V | Prediction test |
| `zhai2025_e` | E-mode HEMT, from pulsed curves | 0.8 µm | 2.25 V | Comparison |
| `hemt_p` | E-mode power HEMT for 100 V, see [power_device.md](../../docs/power_device.md) | 1.3 µm | 3.79 V | Power switch |

`passives.lib` holds the resistor `res_2deg` and the capacitor `cap_mim`. It is not a fit: its values come from `params/`, and `tests/models/run_passives.py` compares them. It does not need MVSG. [passives.md](../../docs/passives.md) explains it.

All the cards are drafts for the typical corner. The threshold voltages come from a line through the steepest part of the transfer curve.

`ngspice/` and `xyce/` hold the same cards. Only the device line and the module name differ. Use a card as a subcircuit:

```spice
.include models/cards/ngspice/hemt_e.lib
X1 drain gate source bulk hemt_e w=36u l=2u lgs=2u lgd=2u nf=2
```

`w` is the total gate width, and `nf` is the number of fingers. The defaults of `l`, `lgs`, and `lgd` are the sizes of the fitted device. Other values are extrapolations.

In ngspice, add `.option warn=1` to get a warning above these voltages: 15 V at the drain and 6 V at the gate for `hemt_e` and `hemt_d`, and 100 V and 7 V for `hemt_p`. Two resistors of 1 TΩ in each card do this check. The other cards and the Xyce cards do not have it.

Load the model first: `pre_osdi mvsg.osdi` in ngspice, or `Xyce -plugin mvsg.so`. Use `reltol=1e-4` and `method=gear` in ngspice, and `method=gear` in Xyce. `hemt_p` needs other settings in ngspice, see [power_device.md](../../docs/power_device.md#how-to-use-it).
