# Tests

- `test_provenance.py` tests the provenance checker. `fixtures/` holds its small input trees.
- `test_make_benchmark.py` tests the benchmark script, and checks that its tables are up to date.
- `test_new_gate_record.py` tests the gate record script.
- `smoke/run_smoke.sh` runs each EDA tool once. It also compiles a Verilog-A resistor with OpenVAF and simulates it in ngspice. Run it in the tool container.
- `test_mvsg_variants.py` tests the script that makes the two simulator versions of MVSG.
- `models/run_mvsg.py` runs MVSG in ngspice and Xyce and compares the results. CI does not run it yet. See `models/mvsg/README.md`.
- `test_fit_summary.py` checks the errors of the model cards against the limits of Gate 2.
- `models/run_cards.py` runs the fitted cards in ngspice and Xyce, with an inverter and a ring oscillator. CI does not run it yet.

Phase 0 starts this directory. Later phases add golden tests for their own parts.
