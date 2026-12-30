# 0008: Place and route with OpenROAD

## Status

Proposed, 2026-12-30.

## Context

The logic cells had different heights, and their pins were not on a grid, so no router could use them. A student had to draw every wire of a larger circuit by hand, as in the 8-bit adder.

A GaN gate with a low output draws current all the time. A block of 100 gates needs about 0.1 A at 5 V. Its supply lines need more metal than those of a CMOS block with the same number of gates.

## Decision

- **Use OpenROAD.** It is open, and the tool container already has it.
- **All cells are 46.4 µm high.** This is 29 steps of a grid of 1.6 µm. A via with its metal is 1.1 µm wide and needs a space of 0.5 µm, so 1.6 µm is the closest grid that permits a via on each line.
- **The pins are on metal2, on the grid.** The wires inside a cell use metal1 and metal3.
- **The rails are 10.7 µm wide, on metal1.** Two rows share each rail, so every second row is upside down. The cells never turn left to right, because the empty space at the edge of a cell is not the same on both sides.
- **Lines of 8 µm on metal4 carry the supply across the rows.** Each supply has one line every 102.4 µm.
- **The capacitance of the wires comes from our own solver.** `make_extraction_rules.py` writes a table for OpenROAD, so both methods use the same layer stack.
- **Each cell has its own timing with the four metals.** The oxide of the upper metals covers the cells, and this adds a little capacitance.

## Consequences

- The gates are up to 7 % larger than before, and the latch and the flip-flop are 8 % smaller. A routed block needs about 40 % of empty area.
- The adder, the gate driver, and the boost converter keep their layouts by hand.
- The timing files changed, because the cells have new layouts.
- Large circuits stay out of reach, because of their power.
