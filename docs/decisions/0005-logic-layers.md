# 0005: Layers and transistor recognition for the logic slice

## Status

Proposed, 2026-12-26.

## Context

The v0.1 preview needs a layout of an inverter with one e-mode HEMT and one d-mode HEMT on one wafer. The layer map, DRC, LVS, and Pcells depend on the process steps. The published process of `yuan2022thesis` is the model for both transistors.

Later parts of the kit need more layers: field plates, resistors, capacitors, the Schottky diode, more metals, the RDL, and bond pads.

## Decision

- **One layer for the e-mode gate.** `gate_e` is the gate metal and the p-GaN under it. The published process etches both with one mask.
- **A separate layer for the d-mode gate.** `gate_d` is a Schottky metal on the AlGaN barrier. In the published process, this metal is also the first wiring layer.
- **The gate layer tells the transistors apart.** LVS needs no marker for e-mode or d-mode.
- **A marker for the drain.** Without `drain_mark`, LVS cannot tell the gate-to-source spacing from the gate-to-drain spacing. Power devices need this difference.
- **Mesa isolation as the first step.** Then a gate line can cross the edge of the mesa. The process specification allows a mesa or an implant. An implant needs another order, because `lo2010isolation` shows that it loses resistance above 600 °C, and the ohmic contact needs 800 °C.
- **Four metals and a 0.5 µm minimum feature.** The owner chose these on 2026-12-26. Only metal1 and metal2 had rules at first. [Decision 0007](0007-metal3-and-metal4.md) adds metal3 and metal4.
- **GDS numbers in groups of ten.** Isolation is 10, gates are 20, ohmic metal is 30, field plates and passive devices are 40, contacts and wires are 50, the RDL and pads are 60, and markers are 90. Labels use datatype 10. Reserved layers already have numbers.
- **Legal and fitted are different.** The design rules set what the Pcells allow. The `FIT` warnings show what the models cover.

## Consequences

- Four metals need more vias, rules, and extraction data than the three metals that were the other choice.
- A gate line that crosses the mesa edge can leak into the side of the 2DEG. The models do not include this.
- An e-mode gate and a d-mode gate cannot connect directly. The connection needs contacts and metal1.
- After the first public release, a change of a GDS number breaks the layouts of users.
- A new process that etches the p-GaN and the gate metal separately needs one more layer. Numbers 22 to 29 are free for it.
