# Ring oscillator

Seven [inverters](../inverter/README.md) in a ring. The output of the last one drives the first one, so the ring never settles. The period gives the delay of one stage: divide it by 14, which is two times the number of stages.

| File | Content |
|---|---|
| `ring.py` | The script that draws the layout and writes the schematic |
| `ring.gds` | The layout. It passes DRC and LVS. |
| `ring.cir` | The schematic, without wires |
| `ring_typical.cir` | The netlist from the layout, with the capacitance of the wires |
| `ring_thin_oxide.cir`, `ring_thick_oxide.cir` | The same, for oxides of 0.3 µm and 1 µm instead of 0.5 µm |

[docs/extraction.md](../../docs/extraction.md) explains how to get the wires from the layout. [validation/](../../validation/README.md) compares this ring with the published one.
