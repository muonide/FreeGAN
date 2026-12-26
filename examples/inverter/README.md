# Inverter

The first circuit of FreeGaN: an inverter for 5 V logic. It has an e-mode switch of 36 µm and a d-mode load of 12 µm. These are the sizes of the published ring oscillator in `yuan2022thesis`.

![Layout of the inverter](inverter.png)

| File | Content |
|---|---|
| `inverter.cir` | The schematic, as a SPICE netlist |
| `inverter.py` | The script that draws the layout |
| `inverter.gds` | The layout. A test checks that it is up to date. |

The gate of the load connects to its source, so the load is always on. When the input is high, the switch pulls the output low against the load, and current flows from the supply to ground.

Draw the layout again:

```bash
klayout -b -r examples/inverter/inverter.py
```

`tech/README.md` shows how to run DRC and LVS on it.
