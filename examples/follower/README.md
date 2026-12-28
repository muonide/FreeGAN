# Your own cell

This page takes one new circuit from a schematic to a checked layout. Copy the files, and change them to make your own circuit. Do the [quick start](../../README.md#quick-start) first, because these steps need the compiled model.

The circuit is a source follower. Its output follows the input, a few volts lower. An e-mode HEMT drives the output, and a d-mode HEMT sinks a constant current. No lab uses this circuit.

| File | Content |
|---|---|
| `follower.cir` | The schematic, as a SPICE netlist |
| `follower.sch` | The same schematic as a drawing, for Xschem |
| `simulate.cir` | A DC simulation at 5 V |
| `follower.py` | The script that draws the layout |

Run the commands from the top of the repository, in the tool container.

## 1. Write the schematic

`follower.cir` has one line for each transistor:

```spice
Xfollow vdd in out sub hemt_e w=36u l=2u lgs=2u lgd=2u nf=2
```

The order of the nets is drain, gate, source, and substrate. LVS needs all five sizes. Start with these values:

| Size | Logic, `hemt_e` and `hemt_d` | 100 V, `hemt_p` |
|---|---|---|
| `l`, `lgs`, and `lgd` | 2 µm each. The models are fitted only there. | 1.3 µm, 0.75 µm, and 4 µm |
| `w` | Your choice. It is the total width of all fingers. | Your choice |
| `nf` | `w` divided by the width of one finger | The same |

### Or draw it

[Xschem](../../tech/xschem/README.md) draws the schematic with the symbols of FreeGaN, and makes the netlist for you:

![Schematic of the source follower](schematic.png)

```bash
xschem --rcfile tech/xschem/xschemrc --no_x --quit --netlist \
  --netlist_path build --netlist_filename follower.cir examples/follower/follower.sch
grep '^X' build/follower.cir
```

```text
Xfollow vdd in out sub hemt_e w=36u l=2u lgs=2u lgd=2u nf=2
Xsink out gnd gnd sub hemt_d w=12u l=2u lgs=2u lgd=2u nf=1
```

This is the same circuit as `follower.cir`.

## 2. Simulate it

```bash
ngspice -b examples/follower/simulate.cir
```

```text
output_at_3v        =  7.37914e-01
output_at_5v        =  2.61312e+00
supply_current      =  -1.42526e-03
```

The output at 5 V is only 2.6 V. The follower needs a gate voltage above its threshold voltage to carry the current of the sink, so the output always stays lower than the input.

**Keep the line `.option warn=1` in your simulation.** The simulator does not stop if a voltage is too high for a real transistor. With this line, ngspice prints a warning. Try it with a supply of 60 V:

```bash
sed 's/^Vdd vdd 0 5/Vdd vdd 0 60/' examples/follower/simulate.cir > examples/follower/too_high.cir
ngspice -b examples/follower/too_high.cir
rm examples/follower/too_high.cir
```

```text
Instance: r.x1.xfollow.rvds Model: x1.xfollow:vds_limit |Vr|=60 has exceeded Bv_max=15
```

The transistor is `xfollow`, `vds_limit` is its drain voltage, and `vgs_limit` is its gate voltage. ngspice stops after five warnings of one kind. Xyce does not check the limits. They are:

| Limit | `hemt_e` and `hemt_d` | `hemt_p` |
|---|---|---|
| Drain to source | 15 V | 100 V. This is the breakdown voltage, so keep a margin. |
| Gate to source | 6 V | 7 V |

## 3. Draw it

```bash
klayout -b -r examples/follower/follower.py -rd output=build/follower.gds
```

The script has four parts: the sizes, the transistors, the wires, and the labels. `metal_bars` gives the place of each terminal, so that you can connect a wire to it. You can also [draw in the KLayout window](../../pcells/README.md#open-the-klayout-window) with the same transistors.

Put one label on each port, on the layer `metal1_label`. The label must have the name of the port in the schematic, and the layout cell must have the name of the subcircuit.

## 4. Check it

```bash
klayout -b -r tech/drc/freegan.drc -rd input=build/follower.gds \
  -rd report=build/follower.lyrdb
klayout -b -r tech/lvs/freegan.lvs -rd input=build/follower.gds \
  -rd schematic=examples/follower/follower.cir \
  -rd report=build/follower.lvsdb -rd netlist=build/follower_extracted.cir
```

```text
DRC: clean
LVS: match
```

## If a check fails

| Message | What to do |
|---|---|
| `DRC: M1.2 (3)` | Three places break rule M1.2. Look it up in the [design rules](../../docs/design_rules.md), and open the report to see the places. |
| `DRC warnings: FIT.1` | The layout is legal, but the model is not fitted for this size. Do not trust the simulation. |
| `LVS: no match` | Compare the circuit in `build/follower_extracted.cir` with your schematic. |
| `LVS error: the net of port VDD has the label IN in the layout` | The transistors are connected correctly, but a label is on the wrong wire. |
| `LVS error: the net of port VDD has no label in the layout` | Add the label, and make sure that it lies on the metal. |
| `LVS error: terminal D of a HEMT_E is on the 100 V net drain` | A logic transistor is connected to the drain of a power transistor. |
| `Can't find a schematic counterpart for the top cell` | The layout cell and the subcircuit have different names. |

## What is still missing

This simulation has no wires. [Wire extraction](../../docs/extraction.md) adds their capacitance. Also simulate the [corners](../../models/corners/README.md), and read the [limitations](../../docs/limitations.md) before you trust a result.
