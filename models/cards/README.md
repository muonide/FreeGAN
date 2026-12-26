# Model cards

`models/fit/fit.py` makes these files. Do not edit them. [models/fit/README.md](../fit/README.md) gives the errors and the limits.

| Card | Device | Gate length | Threshold voltage | Status |
|---|---|---|---|---|
| `jia2021_e` | E-mode HEMT, from DC curves at 25 °C and 200 °C | 1.8 µm | 1.33 V | Draft, typical corner |
| `zhai2025_e` | E-mode HEMT, from pulsed curves at 25 °C | 0.8 µm | 2.25 V | Draft, typical corner |

There is no d-mode card yet. The d-mode device is an open choice, see [docs/target_devices.md](../../docs/target_devices.md).

`ngspice/` and `xyce/` hold the same cards. Only the device line and the module name differ. Use a card as a subcircuit, with the gate width in meters:

```spice
.include models/cards/ngspice/jia2021_e.lib
X1 drain gate source bulk jia2021_e w=36u
```

Load the model first: `pre_osdi mvsg.osdi` in ngspice, or `Xyce -plugin mvsg.so`. Use `reltol=1e-4` in ngspice, and `method=gear` in Xyce.
