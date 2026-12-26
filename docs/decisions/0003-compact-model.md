# 0003: MVSG as the compact model

## Status

Accepted, 2026-12-26.

## Context

FreeGaN needs one transistor model for the e-mode p-GaN HEMT and the d-mode HEMT. The model must have an open license and must run in ngspice and Xyce. The candidates are ASM-HEMT and MVSG_CMC. [The comparison](../model_decision.md) has the test results.

| Question | MVSG_CMC 3.2.0 | ASM-HEMT 101.4.0 |
|---|---|---|
| p-GaN gate stack | Yes | No |
| 400 V switching in ngspice | 17 of 18 runs | 0 of 18 runs |
| 400 V switching in Xyce | 18 of 18 runs | 18 of 18 runs |
| Ring oscillator time in Xyce | 2.3 s to 7.4 s | 0.6 s |
| Works in ngspice without a source change | No | Yes |

Both models needed source changes for Xyce. A fit to synthetic curves was a tie.

## Decision

We use MVSG_CMC, and start with version 3.2.0. The main switch is a p-GaN HEMT, and only MVSG models that gate stack.

The repository keeps the released source unchanged. `models/mvsg/make_variants.py` makes a corrected version for ngspice and an edited version for Xyce.

## Consequences

- We must maintain the edits. A new MVSG release can break them. The script then stops with an error.
- Xyce runs are slower than with ASM-HEMT.
- Model cards need `minc` above zero. `models/mvsg/README.md` lists the simulator settings.
- The Xyce version has no dynamic trapping and no gm dispersion. Dynamic on-resistance (plan task 2.9) needs another solution in Xyce.
- At 400 V, one of 18 runs still fails in ngspice, and field plates need a new test. Phase 6 must solve this.
- `models/mvsg/` contains files under the Educational Community License 2.0.
- Si2 lists a newer version, 5.0.0. We stay on 3.2.0 for now and look at 5.0.0 later.
