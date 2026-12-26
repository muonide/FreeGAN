# Technology files

This directory holds the layer map, the DRC deck, and the LVS deck for the v0.1 logic slice. Parasitic extraction comes later in Phase 3.

| File | Content |
|---|---|
| `layermap.csv` | The GDS number, color, and purpose of each layer. Layers with the status `reserved` have a number, but no rules yet. |
| `freegan.lyp` | The layer names and colors for KLayout. `tools/make_layer_properties.py` makes it from the layer map. |
| `load.rb` | The part that both decks share. It reads the layer map. |
| `drc/freegan.drc` | The design rule check. [docs/design_rules.md](../docs/design_rules.md) explains the rules. |
| `lvs/freegan.lvs` | The layout versus schematic check |

## Check a layout

Run these commands in the tool container, from the top of the repository:

```bash
klayout -b -r tech/drc/freegan.drc -rd input=examples/inverter/inverter.gds -rd report=/tmp/inverter.lyrdb
klayout -b -r tech/lvs/freegan.lvs -rd input=examples/inverter/inverter.gds \
  -rd schematic=examples/inverter/inverter.cir \
  -rd report=/tmp/inverter.lvsdb -rd netlist=/tmp/inverter_extracted.cir
```

The DRC deck writes a report. Open it in KLayout with Tools > Marker Browser. A rule that starts with `FIT` is a warning: the layout is legal, but the models are not fitted there.

The LVS deck prints `LVS: match` or `LVS: no match`.

## Transistors in a netlist

LVS reads and writes each transistor as a subcircuit call:

```spice
X1 drain gate source bulk hemt_e w=36u l=2u lgs=2u lgd=2u nf=2
```

| Parameter | Meaning |
|---|---|
| `w` | Total gate width of all fingers |
| `l` | Gate length |
| `lgs` | Spacing from the gate to the source contact |
| `lgd` | Spacing from the gate to the drain contact |
| `nf` | Number of fingers |

The model subcircuits must have the same names and parameters. The bulk is the silicon substrate of the whole chip, so a cell always has one net `SUB`.
