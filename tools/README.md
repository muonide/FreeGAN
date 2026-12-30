# Tools

- `check_provenance.py` checks that every number traces back to a public source.
- `make_benchmark.py` compares the sources of each quantity and writes `data/benchmark.csv` and `data/spread.csv`.
- `make_layer_properties.py` writes the KLayout layer colors from the layer map.
- `make_layer_stack.py` draws the layer stack and a HEMT from above, and writes the layer tables of the main README.
- `new_gate_record.py` creates a gate record from `docs/gates/TEMPLATE.md`.

Run a script with `--help` to see its options.

Phase 0 fills this directory. Later phases add their own scripts.
