# MVSG_CMC 3.2.0

MVSG is the transistor model of FreeGAN. [docs/model_decision.md](../../docs/model_decision.md) gives the reasons.

| File | Content |
|---|---|
| `mvsg_cmc_3.2.0.va` | The released source, unchanged |
| `LICENSE`, `NOTICE.txt` | License text, and the notice that came with the model |
| `make_variants.py` | Makes the corrected ngspice version and the edited Xyce version. Comments explain each edit. |
| `build.sh` | Compiles both versions |

The released source comes from the [VA-Models](https://github.com/dwarning/VA-Models) collection, commit `bae7b09f`. The official source is the [Si2 Compact Model Coalition](https://si2.org/cmc-standard-models/).

## Build and test

Run these commands in the [FreeGAN container](../../docker/README.md). CI runs them for every change.

```bash
models/mvsg/build.sh /tmp/mvsg
tests/models/run_mvsg.py /tmp/mvsg
```

The build and the test take about one minute each.

## Simulator settings

| Setting | Where | Reason |
|---|---|---|
| `minc`, 1e-12 F for each meter of width | Model card | Some inner nodes have no capacitance. Then ngspice transients fail. |
| `reltol=1e-4` | ngspice | Without it, 23 of 60 logic runs failed. |
| `method=gear` | Xyce, `.options timeint` | The default method rings on GaN ring oscillators. |
| `searchmethod=2` | Xyce, `.options nonlin` | Without it, one DC point of an inverter failed at −40 °C. |

`minc` does not scale with the device width, so calculate it for each width. For example, a device of 100 µm needs `minc=1e-16`. A larger value slows the circuit down. In our 5-stage ring oscillator, 1e-12 F/m gave a period of 543 ps, 1e-11 F/m gave 663 ps, and 1e-13 F/m gave 530 ps. Other circuits did not finish with 1e-13 F/m.

For 400 V switching, use about 1e-10 F/m. With this value, 17 of 18 switching runs at 400 V passed in ngspice, and 18 of 18 passed in Xyce.

Do not use `flagres=1` for a power device. This option replaces the access regions with resistors. The full drain voltage then reaches the inner transistor, and our 400 V switch leaked about 0.1 A/mm in the off state.

In Xyce, the module name is `mvsg_cmc_320`, because Xyce has MVSG 1.1.0 built in.
