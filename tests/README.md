# Tests

- `test_provenance.py` tests the provenance checker. `fixtures/` holds its small input trees.
- `test_make_benchmark.py` tests the benchmark script, and checks that its tables are up to date.
- `test_new_gate_record.py` tests the gate record script.
- `smoke/run_smoke.sh` runs each EDA tool once. It also compiles a Verilog-A resistor and simulates it, in ngspice (with OpenVAF) and in Xyce (with `buildxyceplugin`). Run it in the tool container.
- `test_mvsg_variants.py` tests the script that makes the two simulator versions of MVSG.
- `test_layermap.py` checks the layer map, the KLayout layer colors, and the layer stack in the main README.
- `layout/run_layout_tests.py` tests the DRC deck, the LVS deck, the Pcells, the low-pass filter, and the inverter. Run it in the tool container. `docs/design_rules.md` describes the rules.
- `test_fit_summary.py` checks the errors of the model cards against the limits of Gate 2, and checks the corner files.
- `test_compare_circuits.py` checks that the results of prediction test B match the stored predictions.
- `test_compare_sequential.py` checks the same for prediction test C.
- `test_stdcell.py` checks the logic of the cells and of the adder, without a circuit simulator.
- `stdcell/run_stdcell.py` tests the layouts, the noise margins, and the timing files of the cells, and the layout and the simulation of the adder. Run it in the tool container.
- `platform/run_platform.py` takes the routed adder, a counter, and a very small block from Verilog to a layout, with DRC and LVS. It proves that the gates of the adder have the right function, and simulates it. Run it in the tool container.
- `pex/run_pex.py` tests the wire extraction and the ring oscillator layout. Run it in the tool container.
- `schematic/run_schematic.py` tests the Xschem symbols, and the voltage warnings of the ngspice cards. Run it in the tool container, after `models/mvsg/build.sh`.
- `docs/run_docs.py` runs the commands of the quick start, Labs A to E, the inverter example, the filter example, and the guide to your own cell, and compares the output with the text. `--only lab_d` runs the quick start and one lab. Run it in the tool container.
- `models/run_cards.py` runs the fitted cards in ngspice and Xyce, with an inverter and a ring oscillator. With `--corners`, it runs the corners. CI does not run it yet.
- `models/run_power.py` switches 50 V and 100 V with the card of the power transistor, in ngspice and Xyce. CI does not run it yet.
- `power/run_driver.py` tests the layout of the gate driver and the power stage, checks the metal resistance of the power transistor, and simulates three cases in ngspice and Xyce. Run it in the tool container.
- `power/run_boost.py` tests the layout of the boost converter, and simulates its steady state: the typical case in ngspice and Xyce, and two extreme cases in ngspice. Run it in the tool container.
- `models/run_passives.py` compares the cards of the resistor and the capacitor with `params/`, in ngspice and Xyce, and tests their voltage warnings. Run it in the tool container.
- `models/run_mvsg.py` runs MVSG in ngspice and Xyce and compares the results. See `models/mvsg/README.md`.

Phase 0 starts this directory. Later phases add golden tests for their own parts.
