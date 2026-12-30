# Changelog

This file lists the changes that matter to users of the kit.

## 0.1.0-preview.1 — preview, not released

This version is a preview. No phase gate of the plan has passed, so it is not a release. [docs/limitations.md](docs/limitations.md) says where its results can be wrong.

It has one path from end to end: published device curves, fitted models, and an inverter that passes DRC and LVS.

### Learn

- Add a quick start, from a clean checkout to the checked inverter.
- Add Lab A, device curves and parameter extraction.
- Add Lab B, the inverter and the ring oscillator.
- Add Lab C, the NAND and NOR gates, with a half adder that the student connects.
- Add Lab D, the gate driver and the switching losses.
- Add Lab E, the boost converter, with control logic that the student designs.
- Add the limitations page.
- Add a guide to [your own cell](examples/follower/README.md), and explain how to open the KLayout window.
- Show the results of the prediction tests in the main README.
- Add a drawing of the layer stack and the layer tables to the main README.
- Add a drawing of a HEMT from above, which shows how a gate connects to metal1.
- Extend the prior-art check to GaN power kits and to teaching material.

### Devices and data

- Add public data for the e-mode and d-mode logic HEMTs, with their sources and spread.
- Choose MVSG as the transistor model. Add its source, a build script, and a test in ngspice and Xyce.
- Add five process corners of the v0.1 pair, for ngspice and Xyce.
- Correct the temperature behavior of `hemt_e` and `hemt_d`. Both cards now use curves of their own design up to 300 °C, and the subthreshold swing follows the absolute temperature.
- Correct the current of `hemt_e` at a low drain voltage. The output low of the inverter changes from 0.26 V to 0.28 V, and the cells have new timing files.
- Add a prediction test against published circuits that the fit does not use, with the results of the first round for two GaN processes.
- Add prediction test C, for a published flip-flop, a latch, and logic gates. Most of its values are outside the limits.
- Add prediction test D, for inverters at 300 °C. It failed: 8 of 23 values are inside the limits.
- Add prediction test E, for the inverters of two other published processes. It failed: 9 of 50 values are inside the limits. The published transistor curves miss the same inverters without any model.
- Add prediction test F, for the 100 V transistor in two published circuits. It failed: 3 of 7 values are inside the limits.
- Add the transistor and inverter curves of `lee2023mishemt` and `wang2025trigate`.
- Add `hemt_p`, a draft model card of a 100 V e-mode power HEMT, with its public data, its fit, and a switching test in ngspice and Xyce.
- Correct `hemt_p`. The first card had the threshold voltage of an untypical transistor, 3.8 V. The new card has 2.3 V, from curves of a power transistor, and its current is within 5 % from 25 °C to 150 °C. The gate driver, the boost converter, and Labs D and E have new results.
- Add the resistance of the metal in the 100 V transistor to the gate driver, the boost converter, and Labs D and E. It adds 19 % to the on-resistance of the 1 mm transistor.
- Add a repeatable model fit, and draft model cards for the e-mode and d-mode logic HEMTs.

### Layout and circuits

- Add the layer map, the DRC and LVS decks, the Pcells of the two logic HEMTs, and an inverter layout.
- Add the Pcell of the 100 V power HEMT, with its design rules and its LVS check.
- Add schematic symbols for Xschem, and add Xschem to the container.
- Add voltage limits to the ngspice cards of the three HEMTs. `.option warn=1` prints a warning above them.
- Correct the LVS deck. It accepted a layout with a missing label, or with the labels of two ports exchanged. It now also reports a logic transistor on the drain net of a 100 V transistor.
- Add a resistor from the 2DEG, a MIM capacitor, and a bond pad, with their design rules, LVS, symbols, and an example. Most of their values are assumptions. [docs/passives.md](docs/passives.md) lists them.
- Add a DC simulation of the inverter.
- Add a 7-stage ring oscillator, and the extraction of the wire capacitance.
- Add eight logic cells with noise margins, and with timing files for three corners.
- Add an 8-bit adder of 216 transistors, with the resistance of its supply lines.
- Add a gate driver for the 100 V HEMT, with both on one layout, and a check in 61 cases.
- Add a boost converter from 24 V to 47 V for a load of 0.8 W, with its logic, the gate driver, and the 100 V HEMT on one layout. It has a check in 64 cases, and simulations of its start.
- Add metal3 and metal4, with their design rules, LVS, and wire capacitance. Their values are assumptions, because the published process has two metals.
- Add place and route with OpenROAD. [One command](platform/README.md) takes a small block from Verilog to a layout that passes DRC and LVS.
- Draw the logic cells again, with one height and with their pins on a grid. Add a large buffer, two cells for constant values, and fillers. The timing files have new values, and they cover slower edges.
- Add an [8-bit adder that the tools placed and routed](examples/routed_adder/README.md), and compare it with the adder that we drew by hand.
- The DRC deck prints its result. Both decks accept a relative path for the report.

### Foundation

- Add the repository layout, the licenses, and the contribution rules.
- Add the provenance format and its checker.
- Add the tool container, the smoke tests, and CI.
- Publish the tool container as `freegan-eda`, with the license texts of every tool and of the libraries in it. A second image holds their source code.
- Add the templates for the process specification, the gate records, and the decision records.
- Add Matplotlib and SciPy to the container. It can now run the labs and the model fit, and it works for any user.
