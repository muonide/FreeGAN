# Compact model decision: MVSG or ASM-HEMT

**Status:** Accepted by the owner on 2026-12-26. See [decision 0003](decisions/0003-compact-model.md).

**Plan task:** 2.1

## Recommendation

Use **MVSG_CMC**. Start with version 3.2.0. ASM-HEMT is the fallback.

Both models can do the v0.1 slice. The choice depends on the main switch, which is a p-GaN gate HEMT:

- MVSG has a p-GaN gate stack: a Schottky junction in series with the gate, with its own capacitance and a floating p-GaN node. ASM-HEMT 101.4.0 has one gate diode only.
- MVSG passed 17 of 18 switching runs at 400 V in ngspice. ASM-HEMT passed 0 of 18, with four sets of solver options. In Xyce, both models passed all 18. Gate 2 needs this type of test in both simulators.
- MVSG has convergence problems too, but we found settings for the logic circuits, and then every run passed.

The cost is speed in Xyce (about 2 to 13 times slower than ASM-HEMT) and a small patch that we must maintain.

## Results

All parameter values are placeholders. Tools: ngspice 47, Xyce 7.10, OpenVAF-reloaded cdade270, from `hpretl/iic-osic-tools:2026.12`.

| Question | MVSG_CMC 3.2.0 | ASM-HEMT 101.4.0 |
|---|---|---|
| Compiles for ngspice as released | Yes | Yes |
| Compiles for Xyce as released | No. Works after edits | No. Works after edits |
| Sensible e-mode and d-mode curves | Yes, −40, 25, and 150 °C | Yes, −40, 25, and 150 °C |
| Largest I_D difference, ngspice to Xyce (I_D > 1 µA) | 0.01 % | 0.01 % |
| Ring oscillator period, ngspice to Xyce | Within 0.3 % | Within 0.1 % |
| Logic stress test, ngspice, best settings | 60 of 60 | 60 of 60 |
| Logic stress test, Xyce, best settings | 24 of 24 | 24 of 24 |
| 400 V switching, no field plate, ngspice | 17 of 18 | **0 of 18** |
| 400 V switching, no field plate, Xyce | 18 of 18 | 18 of 18 |
| 5-stage ring in Xyce, median time | 2.3 s (linear access), 7.4 s (full) | 0.6 s |
| 5-stage ring in ngspice, median time | About 0.5 s | About 0.5 s |
| Parameters in the source (model + instance) | 336 + 4 | 233 + 13 |
| p-GaN gate stack | Yes | No |

![Curves of both models](model_curves.png)

The circles (Xyce) lie on the lines (ngspice). The two models differ at high gate bias because the placeholder cards are not matched.

### Settings that the logic tests need

| Model | ngspice | Xyce |
|---|---|---|
| MVSG | Corrected source, `minc=1e-16`, and `flagres=1` or `reltol=1e-4` | Edited source, `minc=1e-16`, `method=gear`, and `searchmethod=2` for DC |
| ASM-HEMT | None | Edited source, `method=gear` |

- MVSG as released, with the p-GaN stack on, fails nearly every ngspice transient (3 of 60 passed with `reltol=1e-4`, 0 of 60 with defaults). There are two causes:
  1. The inner nodes of the access-region transistors have no capacitance. The model parameter `minc` adds a small one. The option `flagres=1` replaces these transistors with linear resistors.
  2. The source writes the p-GaN capacitor as `C(V)*ddt(V)`. We changed this one statement to `ddt(Q(V))`.
- `minc` does not scale with width. Use about 1e-12 F for each meter of width, which is 1e-16 F for a 100 µm device. The tests in this report used 1e-16 F for every logic device. This is too much for the 10 µm loads. The ring oscillator period changes by about 2 % between 1e-13 and 1e-12 F/m, and by 22 % between 1e-12 and 1e-11 F/m.
- For 400 V switching, MVSG needs a larger `minc`: about 1e-10 F for each meter of width. With 1e-12 F/m, 11 of 18 ngspice runs passed.
- Do not use `flagres=1` at 400 V. The switch then leaks about 0.1 A/mm in the off state.
- `flagres=1` changes the device. In our test the ring period fell by 14 %. Fit the card with the same setting that you use for simulation.
- Without `searchmethod=2`, one of the 251 points of the MVSG inverter sweep failed in Xyce at −40 °C.
- Xyce with its default method rings on ASM-HEMT, and some runs take more than 15 s. Use `method=gear`.
- ASM-HEMT showed a kink in I_D–V_DS at high current with the default access-region equation. Set `ars` and `ard` to remove it. With them set, 58 of 60 runs passed in ngspice instead of 60 of 60.

### How we tested 400 V switching

The test is a double pulse into an inductor. It has 18 cases: six pairs of switch width (100 to 800 mm) and inductance (100 to 400 µH), at three temperatures. A run passes if it reaches the end, the switch is below 20 V when on and above 380 V when off, and the peak current is within 5 % of the expected value.

**Correction, 2026-12-26:** the first version of this report said that MVSG passed 3 of 3 runs in both simulators. In that test, the MVSG switch was too small for the load. At 25 and 150 °C it stayed at 400 V in the on state. The numbers above come from the new test and replace the old ones.

### Fit

We fitted nine DC parameters of each model to six synthetic devices. The curves come from a formula that belongs to neither model. The result is a tie. The on-region RMS error was 7 to 13 % for MVSG and 6 to 13 % for ASM-HEMT, with 146 to 191 simulator runs for each fit. Subthreshold error was 0.3 to 0.4 decades for MVSG and 0.4 to 0.5 decades for ASM-HEMT. Several parameters stopped at their limits. This test does not show which model fits real data better.

## Xyce

Xyce does not load OSDI files. It compiles Verilog-A with its own tool (ADMS), which accepts less of the language. We found no OSDI loader in the 7.10 source.

`models/mvsg/make_variants.py` makes the edited MVSG sources. A similar script edited ASM-HEMT for this test. The device equations stay the same, but some options are removed for Xyce:

- Both models: dynamic trapping. Phase 2 needs trapping only in v1.x.
- MVSG: gm dispersion.
- ASM-HEMT: the collapsed-node form of the fast field-plate option.

Xyce 7.10 also has MVSG 1.1.0 built in (MOSFET level 2002). That version has no p-GaN stack, so we did not use it.

## License

Both models use the Educational Community License 2.0 (ECL-2.0). This is Apache-2.0 with a narrower patent grant. It permits changes and redistribution. FreeGAN can include the files. This is a reading of the license text, not legal advice.

- The model files stay under ECL-2.0. Do not relabel them as Apache-2.0.
- `models/mvsg/` has the license text and the NOTICE file. The build script marks the files that it changes.
- MVSG 3.2.0 has the license statement in the source file. The ASM-HEMT 101.4.0 source file does not. Its license is in a separate file in the [VA-Models](https://github.com/dwarning/VA-Models) collection, dated 2018. If we use ASM-HEMT, confirm this in the official package first.

## What is not proven

- **Newer versions.** The [Si2 page](https://si2.org/cmc-standard-models/) lists MVSG 4.0.0 and 5.0.0, and ASM-HEMT 101.5.0 and 101.6.0. We tested older versions, because Si2 sends the new ones by email after a form. A new version can change this comparison.
- **Field plates at 400 V.** Early runs with one field plate failed in part for both models. The MVSG switch in those runs was too small for the load, so the counts are not valid. Repeat this test before the power devices (Phase 6).
- **Real data.** No model has been fitted to a real device yet. Capacitance was not fitted.

## Test files

The repository has the MVSG half of the tests: `tests/models/run_mvsg.py`. It does not have the ASM-HEMT source, the logic stress test, or the fit comparison. The license of the ASM-HEMT source needs a check first, and the kit does not use that model.

## Next steps

1. Fit MVSG 3.2.0 to public data for one e-mode and one d-mode logic device.
2. Test MVSG 5.0.0 later.
