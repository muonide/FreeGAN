# Tests

- `test_provenance.py` tests the provenance checker. `fixtures/` holds its small input trees.
- `test_new_gate_record.py` tests the gate record script.
- `smoke/run_smoke.sh` runs each EDA tool once. It also compiles a Verilog-A resistor with OpenVAF and simulates it in ngspice. Run it in the tool container.

Phase 0 starts this directory. Later phases add golden tests for their own parts.
