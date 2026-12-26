# 0004: Tools for Xyce model plugins

## Status

Accepted, 2026-12-26.

## Context

Phase 2 must run the same compact model in ngspice and in Xyce. ngspice loads an OSDI file from OpenVAF. Xyce 7.10 cannot load OSDI files. It needs a plugin, and its script `buildxyceplugin` builds one from the Verilog-A source. The script calls ADMS, which translates Verilog-A to C++, and then a C++ compiler. The image from ADR 0002 did not have these tools.

## Decision

We add ADMS from the pinned upstream image, and the Ubuntu packages for g++, libtool, bc, and the MPI headers. The image also gets NumPy, because the model tests use it. A smoke test builds a plugin from `tests/smoke/resistor.va` and simulates a voltage divider in Xyce. The result must be within 1e-6 V of the expected value.

## Consequences

- One container can build and run a Verilog-A model in both simulators.
- The image grows from about 0.6 GB to about 0.7 GB compressed.
- The upstream build does not record the commit of ADMS. `TOOL_VERSIONS.md` gives its version, 2.3.7. The digest of the upstream image fixes the program.
- `buildxyceplugin` does not accept every Verilog-A model. Some models need edits first.
