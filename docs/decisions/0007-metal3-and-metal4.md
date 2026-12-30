# 0007: Metal3 and metal4

## Status

Proposed, 2026-12-30.

## Context

The process has four metals, but only metal1 and metal2 had design rules. The logic cells use both. A router needs layers of its own to connect cells, and a block of GaN logic needs strong supply lines, because each gate draws current all the time.

The published process, `yuan2022thesis`, has two metals. We found no public source that gives the thickness or the rules of a third and a fourth metal for this process.

## Decision

- **Metal3 is a copy of metal2.** It has the same thickness, the same resistance, and the same rules.
- **Metal4 is 1 µm thick.** It is for supply lines and long wires. Its resistance is 0.042 Ω/sq, which is 30 % of that of metal2. We calculate it from the resistivity of the measured film.
- **Metal4 has a smallest width and space of 1 µm.** Then a line is as wide as it is high. The smallest feature of the process stays at 0.5 µm.
- **All vias have the same size**, 0.5 µm, as via1. A via can stand on another via.
- **A chip has two metals or four.** A chip without metal3 and metal4 leaves out the steps for them. The oxide on top, with the holes for the bond wires, is above the top metal. The DRC deck and the wire extraction look at the layout to see which kind it is.

All of these values are assumptions. `params/metal_stack.yaml` and `params/design_rules.yaml` mark them.

## Consequences

- The layouts with two metals do not change, and their results stay the same.
- A pad of a chip with four metals needs all four metals. The Pcell `pad` has an option for this.
- The thick metal4 is not a replacement for the RDL. The RDL has no rules yet.
- Nobody has measured the resistance of a via of this process. The extraction does not include it.
