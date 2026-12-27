# FreeGaN

FreeGaN is an open, predictive process design kit (PDK) for gallium nitride on silicon (GaN-on-Si). It is for education, research, and open-source EDA. FreeGaN is not a real fab process. You cannot manufacture a chip with it.

[![CI](https://github.com/muonide/freegan/actions/workflows/ci.yml/badge.svg)](https://github.com/muonide/freegan/actions/workflows/ci.yml)

**Version 0.1.0-preview.1. This is a preview, not a release.** It has one path from end to end: published device curves, fitted transistor models, and an inverter layout that passes DRC and LVS. No phase gate of the plan has passed yet. Read the [limitations](docs/limitations.md) before you use a result.

| The preview has | It does not have yet |
|---|---|
| One e-mode and one d-mode HEMT for 5 V logic | 650 V devices |
| A draft model card of a [100 V power HEMT](docs/power_device.md) | Its layout, corners, and trapping |
| Model cards and five process corners for ngspice and Xyce | Trapping, mismatch, and the resistance of wires |
| DRC, LVS, and Pcells for the two HEMTs | Rules for metal3, metal4, and the other devices |
| Eight logic cells with timing files, a ring oscillator, and an 8-bit adder | Place and route |

## Quick start

You need Git, Docker, and an x86-64 computer. We tested these steps on Linux only.

### 1. Start the tool container

The container holds every tool at a fixed version. The download is about 0.8 GB, and it needs about 3.4 GB on the disk. [TOOL_VERSIONS.md](TOOL_VERSIONS.md) lists them.

```bash
git clone https://github.com/muonide/freegan.git
cd freegan
docker run --rm -it --user "$(id -u):$(id -g)" -v "$PWD:/work" \
  "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)"
```

If Docker answers `unauthorized` or `denied`, the image is still private. [Build it yourself](docker/README.md#build-the-image), and then run the last command again.

Your files are in `/work` in the container. Run all the commands below there. They write their results to `build/`, and Git ignores that directory.

### 2. Compile the transistor model

This takes one to two minutes.

```bash
models/mvsg/build.sh build/mvsg
```

The output is long. It must contain this line:

```text
This plugin provides the Verilog-A modules: mvsg_cmc_320
```

### 3. Compare a transistor with its published curves

```bash
examples/lab_a/lab_a.py transfer hemt_e
examples/lab_a/lab_a.py threshold hemt_e
```

The first command draws the plot `build/lab_a/transfer_hemt_e.png`. The second command extracts the threshold voltage in four ways:

```text
Steepest line                         1.78    1.75 V
Steepest line, minus half of VDS      1.53    1.50 V
Constant current, 0.01 mA/mm          1.26    1.27 V
Constant current, 1 mA/mm             1.60    1.64 V
```

[Lab A](docs/labs/lab_a.md) explains why the four values differ.

### 4. Simulate the inverter

```bash
ngspice -b examples/inverter/simulate.cir
```

```text
output_high         =  5.00000e+00
output_low          =  2.76211e-01
switching_point     =  2.38738e+00
```

### 5. Check the layout of the inverter

DRC compares the layout with the design rules. LVS compares the layout with the netlist from step 4.

```bash
klayout -b -r tech/drc/freegan.drc -rd input=examples/inverter/inverter.gds \
  -rd report=build/inverter.lyrdb
klayout -b -r tech/lvs/freegan.lvs -rd input=examples/inverter/inverter.gds \
  -rd schematic=examples/inverter/inverter.cir \
  -rd report=build/inverter.lvsdb -rd netlist=build/inverter_extracted.cir
```

```text
DRC: clean
LVS: match
```

[examples/inverter/](examples/inverter/README.md) shows the layout and explains the circuit.

## Next steps

- **Learn:** do [Lab A](docs/labs/lab_a.md), device curves and parameter extraction. Then do [Lab B](docs/labs/lab_b.md), the inverter and the ring oscillator.
- **Draw a transistor:** use the [Pcells](pcells/README.md).
- **Look up a rule or a source:** read the [design rules](docs/design_rules.md) and the [device data](docs/target_devices.md).
- **Help:** read [CONTRIBUTING.md](CONTRIBUTING.md). The [limitations](docs/limitations.md) list the gaps that need work. Most of them need public data or a reviewer.

## License

| Paths | License |
|---|---|
| `docs/` | Creative Commons Attribution 4.0, see [LICENSE-docs](LICENSE-docs) |
| `models/mvsg/`, except `build.sh`, `make_variants.py`, and `README.md` | Educational Community License 2.0, see [models/mvsg/LICENSE](models/mvsg/LICENSE) |
| All other paths | Apache License 2.0, see [LICENSE](LICENSE) |

The tools in the container keep their own licenses.

## The no-NDA rule

> FreeGaN contains only public information. Do not contribute material that came from a non-disclosure agreement, a foundry PDK, a confidential document, or an internal company source. This includes numbers, rules, layouts, and model parameters. If you are not sure, ask before you submit.

[CONTRIBUTING.md](CONTRIBUTING.md) has the other rules.

## Run the tests

Run these commands in the container:

```bash
python tools/check_provenance.py
pytest
tests/smoke/run_smoke.sh
tests/layout/run_layout_tests.py
tests/stdcell/run_stdcell.py
```

The first two also work outside the container, with Python 3.11 or later. Use a virtual environment, because some Linux systems do not let `pip` change the system Python:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

[tests/README.md](tests/README.md) describes each test.

## Plan

- [Limitations](docs/limitations.md)
- [Changelog](CHANGELOG.md)
- [Development plan](docs/plan/freegan_plan.pdf)
- [Executive summary](docs/plan/freegan_exec_summary.pdf)
