# Examples

This directory holds example designs and the scripts of the labs.

- `inverter/` holds the first circuit, with its schematic, simulation, and layout.
- `follower/` holds a source follower, and shows how to make [your own cell](follower/README.md).
- `rc_filter/` holds a [low-pass filter](rc_filter/README.md) with a resistor, a capacitor, and bond pads.
- `ring_oscillator/` holds a 7-stage ring oscillator, with its layout and its wires.
- `adder/` holds an 8-bit adder of 216 transistors, with its supply lines and its timing.
- `routed_adder/` holds the same function, but the tools [placed and routed](routed_adder/README.md) it from Verilog.
- `boost/` holds a [boost converter](boost/README.md) from 24 V to 47 V, with its control logic, the gate driver, and the 100 V transistor on one chip.
- `lab_a/` to `lab_e/` hold the scripts of the [labs](../docs/labs/README.md). `lab_c/` and `lab_e/` also hold the netlists that the student completes, with the answers.

Later phases add an example for each part that they finish. Phase 9 completes the education material.
