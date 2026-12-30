# Standard cells

Logic cells for 5 V, with their layouts, their wires, and timing files for a digital design flow. [Place and route](../../platform/README.md) makes a layout from Verilog with them.

| Cell | Function | Transistors | Area |
|---|---|---|---|
| `inv_x1`, `inv_x2` | Inverter | 2 and 2 | 594 µm² and 965 µm² |
| `buf_x2`, `buf_x4` | Buffer | 4 and 4 | 1559 µm² and 2673 µm² |
| `nor2_x1`, `nor3_x1` | NOR | 3 and 4 | 1188 µm² and 1782 µm² |
| `nand2_x1` | NAND | 3 | 1930 µm² |
| `latn_x1` | Latch, open when the clock is low | 13 | 6979 µm² |
| `dff_x1` | Flip-flop, rising clock edge | 20 | 11433 µm² |
| `tieh_x1`, `tiel_x1` | Constant 1 and constant 0 | 1 and 1 | 594 µm² each |
| `fill_x1`, `fill_x2`, `fill_x4`, `fill_x8` | Empty cells that close the gaps in a row | 0 | 74 µm² to 594 µm² |

All cells are 46.4 µm high, and their pins are on metal2 on a grid of 1.6 µm. All cells pass DRC and LVS.

| File | Content |
|---|---|
| `cells.py` | The gates and the transistor sizes of each cell |
| `draw_cells.py` | The script that draws the layouts and writes the schematics |
| `freegan_stdcell.gds`, `freegan_stdcell.cir` | The layouts and the schematics |
| `freegan_stdcell.lef` | The outline and the pins of each cell, for a router |
| `extract.py` | The script that finds the wire capacitance. It takes about 30 minutes. |
| `freegan_stdcell_wires.cir` | The netlists with the wire capacitance |
| `characterize.py` | The script that simulates the cells |
| `noise_margins.csv` | Levels and noise margins of the gates, in all corners, from −40 °C to 150 °C |
| `freegan_stdcell_<corner>.lib` | Timing and static power in the Liberty format, for three corners |

## How the gates work

Each gate has d-mode loads that are always on, and e-mode switches that pull the output low against them. This has three effects:

- **A gate draws current when its output is low.** An `inv_x1` then uses 3.5 mW at 25 °C.
- **The output low is not 0 V.** It is 0.28 V at 25 °C, and up to 0.70 V in the worst corner.
- **A NOR is better than a NAND.** The switches of a NAND are in series, so they must be wider. Use NOR where you can.

## Sizes

The switch has a width of 18 µm and the load has 6 µm. This is the ratio of the published circuits in `yuan2022thesis`, at half the size. In a series stack, each switch has 36 µm.

We doubled the stack because the published ratio gives a poor output low in the worst corner. With the same width for each switch, the output low of the NAND is 1.5 V in the corner `sf` at 150 °C, and a noise margin of 0.77 V remains. The doubled stack gives 0.70 V and 1.57 V.

With these sizes, the smallest noise margins of all gates, corners, and temperatures are 1.02 V (low) and 1.47 V (high).

## Use the timing files

| File | Corner | Temperature |
|---|---|---|
| `freegan_stdcell_tt_25C.lib` | Typical | 25 °C |
| `freegan_stdcell_ss_150C.lib` | Slow | 150 °C |
| `freegan_stdcell_ff_m40C.lib` | Fast | −40 °C |

Run this command in the container. It maps the counter of the test to the cells:

```bash
yosys -p "read_liberty -lib libs/stdcell/freegan_stdcell_tt_25C.lib
  read_verilog tests/stdcell/counter.v; synth -top counter
  dfflibmap -liberty libs/stdcell/freegan_stdcell_tt_25C.lib
  abc -liberty libs/stdcell/freegan_stdcell_tt_25C.lib
  stat -liberty libs/stdcell/freegan_stdcell_tt_25C.lib"
```

[The adder](../../examples/adder/README.md) shows a timing analysis with OpenSTA.

## Limits

- **The delays are predictions.** They have the errors of the transistor models. The [prediction tests](../../validation/README.md) show that the model is probably too fast at 25 °C, and that the delay grows a little too fast with temperature.
- **The timing files have static power only.** The dynamic power is not in them.
- **The input capacitance is an average over a complete edge.** It makes the timing analysis of the adder 28 % to 35 % slower than a simulation, so it is on the safe side. With the charge up to 3.5 V only, the analysis was 7 % too fast in the typical corner, so we did not use it.
- **Hold times stop at −4 ns.** The search ends there. In the slow file, some values are at this limit, and the real value is more negative. This is on the safe side.
