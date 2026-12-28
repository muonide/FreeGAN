# Low-pass filter with bond pads

This example uses the resistor, the capacitor, and the bond pad. Their values are mostly assumptions. [passives.md](../../docs/passives.md) lists them.

| File | Content |
|---|---|
| `rc_filter.cir` | The schematic: a resistor of 10 kΩ and a capacitor of 1 pF |
| `simulate.cir` | An AC simulation at 25 °C and 150 °C |
| `rc_filter.py` | The script that draws the layout, with three pads |

Run the commands from the top of the repository, in the tool container. This example does not need the transistor model.

## Simulate it

```bash
ngspice -b examples/rc_filter/simulate.cir
```

```text
corner_25c          =  1.38798e+07
corner_150c         =  6.68312e+06
```

Without parasitics, the corner frequency would be 1 / (2π × 10 kΩ × 1 pF) = 15.9 MHz. The output pad adds 0.14 pF, so the simulation gives 13.9 MHz. At 150 °C, the frequency falls to less than half, because the resistance of the 2DEG grows. Do not use this resistor where a time must stay constant.

## Draw it and check it

```bash
mkdir -p build
klayout -b -r examples/rc_filter/rc_filter.py -rd output=build/rc_filter.gds
klayout -b -r tech/drc/freegan.drc -rd input=build/rc_filter.gds \
  -rd report=build/rc_filter.lyrdb
klayout -b -r tech/lvs/freegan.lvs -rd input=build/rc_filter.gds \
  -rd schematic=examples/rc_filter/rc_filter.cir \
  -rd report=build/rc_filter.lvsdb -rd netlist=build/rc_filter_extracted.cir
```

```text
DRC: clean
LVS: match
```

LVS measures the length and the width of the resistor and the capacitor. It does not check the pads. If you connect the plates of the capacitor the other way around, LVS reports `no match`.
