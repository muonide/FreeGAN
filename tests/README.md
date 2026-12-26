# Tests

- `test_provenance.py` tests the provenance checker. `fixtures/` holds its small input trees.
- `test_make_benchmark.py` tests the benchmark script, and checks that its tables are up to date.
- `test_new_gate_record.py` tests the gate record script.
- `smoke/run_smoke.sh` runs each EDA tool once. It also compiles a Verilog-A resistor and simulates it, in ngspice (with OpenVAF) and in Xyce (with `buildxyceplugin`). Run it in the tool container.
- `test_mvsg_variants.py` tests the script that makes the two simulator versions of MVSG.
- `models/run_mvsg.py` runs MVSG in ngspice and Xyce and compares the results. See `models/mvsg/README.md`.

Phase 0 starts this directory. Later phases add golden tests for their own parts.
