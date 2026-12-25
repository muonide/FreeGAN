# Test fixtures

`valid/` is a small, correct tree.
Each other directory holds only the files that differ from `valid/`.
The test copies `valid/`, then copies the other directory on top of it.
The tests use the real `provenance/schema.json`.
