# Place and route

These files take a circuit from Verilog to a GaN layout that passes DRC and LVS. Yosys chooses the cells, and OpenROAD places them and draws the wires. [The routed adder](../examples/routed_adder/README.md) is an example with its results.

## Run it

Run this command from the top of the repository, in the [FreeGAN container](../docker/README.md). It routes a 4-bit counter in about 10 seconds:

```bash
platform/place_and_route.py tests/stdcell/counter.v counter --clock clk
```

The results go to `build/counter/`:

| File | Content |
|---|---|
| `counter.gds` | The layout |
| `counter.cir` | The netlist for LVS |
| `counter.spef` | The resistance and the capacitance of the wires |
| `counter.txt` | The area, the timing, the power, and the voltage drop |
| `counter.v`, `counter.def`, `counter.odb` | The placed gates and the wires, for other tools |
| `*.log` | The messages of each tool |

The script stops with an error if the router leaves a mistake, or if DRC or LVS finds a difference. `platform/place_and_route.py --help` lists the options. `platform/spef_to_spice.py build/counter/counter` writes a netlist with the wires, for a simulation in ngspice.

## Choose the options

- **`--clock` and `--period`** give the clock input and its period in nanoseconds. The script then adds buffers for the clock, and corrects the hold times. It assumes that the other signals change after 20 % of the period.
- **`--utilization`** is the part of the area that has cells. The default is 60 %. If OpenROAD finds no place for a cell, use a lower number.
- **`--library`** chooses the corner of the timing: `tt_25C`, `ss_150C`, or `ff_m40C`.

## What to expect

- **The power sets the size limit.** A gate with a low output draws about 3.5 mW, also when nothing changes. Use the flow for some tens to a few hundred gates. An arithmetic unit with 240 cells and hold buffers used 0.7 W in our test.
- **Watch the voltage drop.** The supply lines are 8 µm wide on the thick metal4, and the current enters them at the lower edge of the block. In the same test, the drop was 0.05 V. It grows with the height of the block, and with the power for each area.
- **Do not put a hot block in a real package without a thermal check.** The flow has no thermal analysis.

## How it works

1. `place_and_route.py` runs Yosys, and then OpenROAD with `flow.tcl`.
2. `floorplan.tcl` makes the rows, `tracks.tcl` makes the routing grid, and `power_grid.tcl` draws the supply lines.
3. OpenROAD places the cells, adds buffers, and draws the wires on metal2, metal3, and metal4. The cells use metal1 for their own wires. Fillers close the gaps in the rows.
4. OpenROAD finds the resistance and the capacitance of the wires, and then the timing. `supply.tcl` finds the voltage drop.
5. `def_to_gds.py` adds the layouts of the cells, and the DRC and LVS decks check the block.

| Metal | Direction | Grid | Use |
|---|---|---|---|
| Metal1 | Horizontal | 1.6 µm | Inside the cells, and the supply rails |
| Metal2 | Vertical | 1.6 µm | Pins of the cells, and signals |
| Metal3 | Horizontal | 1.6 µm | Signals, and some wires in the cells |
| Metal4 | Vertical | 3.2 µm | Supply lines, and long signals |

[Decision 0008](../docs/decisions/0008-place-and-route.md) gives the reasons.

## Files with values

| File | Made by | From |
|---|---|---|
| `freegan.tlef`, the rules for the router | `make_tech_lef.py` | `params/design_rules.yaml`, `params/metal_stack.yaml`, and `freegan.rules` |
| `freegan.rules`, the capacitance of wires | `make_extraction_rules.py`, about 3 minutes | `params/metal_stack.yaml`, with the 3D solver in `tech/pex/` |

Do not edit these two files. Change the values in `params/`, and run the scripts again.

`freegan.rules` has the capacitance of a wire for each distance to its neighbors, and for each metal above and below it. For three wires of a small routed block, OpenROAD gives 1 % to 6 % more than the 3D solver.

## Limits

- **The values of metal3 and metal4 are assumptions**, and so is the resistance of a via, 1 Ω. No public source gives them for this process.
- **OpenROAD reports static power only.** The timing files have no dynamic power.
- **There is no check of the current density.** The report gives the largest current in one piece of a supply line.
- **The flow has no antenna rules, no metal density rules, and no macros.** It makes logic blocks only. Add the pads and the power devices by hand.
