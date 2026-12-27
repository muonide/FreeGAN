# Inverter

The first circuit of FreeGaN: an inverter for 5 V logic. It has an e-mode switch of 36 µm and a d-mode load of 12 µm. These are the sizes of the published ring oscillator in `yuan2022thesis`.

![Layout of the inverter](inverter.png)

| File | Content |
|---|---|
| `inverter.cir` | The schematic, as a SPICE netlist |
| `simulate.cir` | A DC simulation of the inverter at 5 V |
| `inverter.py` | The script that draws the layout |
| `inverter.gds` | The layout. A test checks that it is up to date. |

The gate of the load connects to its source, so the load is always on. When the input is high, the switch pulls the output low against the load, and current flows from the supply to ground.

## Simulate it

First compile the model, as in the [quick start](../../README.md#quick-start). Run the commands on this page from the top of the repository.

```bash
ngspice -b examples/inverter/simulate.cir
```

```text
output_high         =  5.00000e+00
output_low          =  2.76211e-01
switching_point     =  2.38738e+00
supply_current      =  -1.40621e-03
```

The low output is 0.28 V, not 0 V, because the load never turns off. For the same reason, the inverter draws 1.4 mA from the supply when its output is low. The sign is negative, because SPICE counts the current into the supply.

## Change it

The Python script draws the layout again:

```bash
klayout -b -r examples/inverter/inverter.py
```

If you change a size in `inverter.py`, change it in `inverter.cir` too. LVS finds the difference if you forget one of them.

`tech/README.md` shows how to run DRC and LVS on it.
