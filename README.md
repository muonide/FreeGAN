# FreeGAN

FreeGAN is an open, predictive process design kit (PDK) for gallium nitride on silicon (GaN-on-Si). It is for education, research, and open-source EDA. FreeGAN is not a real fab process. You cannot manufacture a chip with it.

[![CI](https://github.com/muonide/freegan/actions/workflows/ci.yml/badge.svg)](https://github.com/muonide/freegan/actions/workflows/ci.yml)

**Version 0.1.0-preview.1. This is a preview, not a release.** It has one path from end to end: published device curves, fitted transistor models, and an inverter layout that passes DRC and LVS. No phase gate of the plan has passed yet. Read the [limitations](docs/limitations.md) before you use a result.

**"Predictive" does not mean accurate.** It means that the kit describes a process that nobody runs, as other predictive PDKs do. We test the models against published circuits that the fit does not use, and most of these tests failed:

| [Test](validation/README.md) | Values inside the limits |
|---|---|
| A, inverters of another process, 25 °C to 200 °C | 33 of 45 |
| B, inverter and ring oscillators of the FreeGAN process | 11 of 13 |
| C, flip-flop, latch, and logic gates | 9 of 28 |
| D, inverters at 300 °C | 8 of 23 |
| E, inverters of two other processes | 9 of 50 |
| F, the 100 V transistor in two gate driver circuits | 3 of 7 |

These are the first results of each test. Later models do better in test C, but they are not a blind test. Use the kit to learn, and to compare designs with each other. Do not use it to promise the performance of a real chip.

| The preview has | It does not have yet |
|---|---|
| One e-mode and one d-mode HEMT for 5 V logic | 650 V devices |
| A draft of a [100 V power HEMT](docs/power_device.md) | Its corners, trapping, and thick metal |
| Model cards and five process corners for ngspice and Xyce | Trapping, mismatch, and the resistance of wires |
| DRC, LVS, and Pcells for the three HEMTs | Rules for the RDL and the Schottky diode |
| A [resistor, a capacitor, and a bond pad](docs/passives.md), mostly with assumed values | Measured values, their corners, and protection against static discharge |
| Logic cells with timing files, a ring oscillator, and an 8-bit adder | Measured cells |
| [Place and route](platform/README.md) with OpenROAD, from Verilog to a checked layout | Checks of the heat and the current density |
| A draft of a [gate driver](libs/power/README.md) with the 100 V HEMT on one chip, and a [boost converter](examples/boost/README.md) from 24 V to 47 V | A closed control loop, and protection circuits |

## Quick start

You need Git, Docker, and an x86-64 computer. We tested these steps on Linux only.

### 1. Start the tool container

The container holds every tool at a fixed version. The download is about 0.8 GB, and it needs about 3.4 GB on the disk. [TOOL_VERSIONS.md](TOOL_VERSIONS.md) lists them.

```bash
git clone https://github.com/muonide/freegan.git
cd freegan
docker run --rm -it --user "$(id -u):$(id -g)" -v "$PWD:/work" \
  "ghcr.io/muonide/freegan-eda:$(docker/image_tag.sh)"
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

## Layer stack

The first drawing cuts through one e-mode HEMT and one d-mode HEMT. S is the source, and D is the drain. The dashed blue line is the 2DEG, a thin sheet of electrons that carries the current. The e-mode gate interrupts the 2DEG at 0 V, and the d-mode gate does not.

The gates look unconnected there, because the cut misses their contacts. The second drawing shows a transistor from above. The gate continues past the active area, and a contact connects its end to metal1. From there, vias go up to the higher metals, as for the source and the drain.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/layer_stack_dark.svg">
  <img src="docs/layer_stack_light.svg" width="450" alt="Cross-section of the FreeGAN layers, not to scale. From the bottom: silicon, AlN, GaN, the 2DEG, and AlGaN. On the AlGaN are the ohmic source and drain contacts, an e-mode gate with p-GaN under its metal, and a d-mode gate without p-GaN. Contacts and the four metals with their vias are above them in oxide. Dashed outlines show the planned layers: via_rdl and rdl.">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hemt_top_view_dark.svg">
  <img src="docs/hemt_top_view_light.svg" width="368" alt="An e-mode HEMT from above. The gate is a long strip between the source and the drain. It continues past the active area and under the source metal. At its end, a circle marks the gate contact, which connects the gate to its own piece of metal1. A dashed line across the middle of the transistor shows where the cross-section cuts. It does not touch the gate contact.">
</picture>

The cross-section is not to scale: the GaN is some micrometers thick, and the AlGaN on it is some nanometers thick. This is not the stack of a real foundry, and nobody has made a chip with it. The thicknesses are draft values. They come from public sources, except where a table says "assumed".

<!-- layer tables: start -->

### Layers that you can draw today

| Layer | GDS | What it is | Material and thickness |
| --- | --- | --- | --- |
| `active` | 10 | 2DEG area that stays after the mesa etch | 2DEG under 15 nm of AlGaN |
| `gate_e` | 20 | E-mode gate: gate metal and the p-GaN under it, etched with one mask | Tungsten, 0.2 µm (assumed), on 80 nm of p-GaN |
| `gate_d` | 21 | D-mode gate: Schottky metal on the AlGaN barrier | Schottky metal, 0.2 µm (assumed) |
| `ohmic` | 30 | Ohmic metal of the source and the drain | Metal, 0.2 µm (assumed) |
| `mim_top` | 46 | Top plate of the MIM capacitor, on a thin nitride on metal1 | Metal, on 200 nm (assumed) of silicon nitride |
| `contact` | 50 | Contact from metal1 to ohmic metal or gate metal | Metal, through the oxide |
| `metal1` | 51 | First metal | 0.23 µm: 30 nm of Ni and 200 nm of Au |
| `metal1_label` | 51/10 | Net names on metal1 | — |
| `via1` | 52 | Via from metal1 to metal2 | Metal, through the oxide |
| `metal2` | 53 | Second metal | 0.32 µm: 20 nm of Ti and 300 nm of Au |
| `metal2_label` | 53/10 | Net names on metal2 | — |
| `via2` | 54 | Via from metal2 to metal3 | Metal, through the oxide |
| `metal3` | 55 | Third metal | 0.32 µm (assumed), the same metal as metal2 |
| `metal3_label` | 55/10 | Net names on metal3 | — |
| `via3` | 56 | Via from metal3 to metal4 | Metal, through the oxide |
| `metal4` | 57 | Fourth metal, thick | 1 µm (assumed), mostly gold |
| `metal4_label` | 57/10 | Net names on metal4 | — |
| `pad_opening` | 62 | Opening in the top passivation | Hole in the oxide above the top metal |
| `drain_mark` | 90 | Marker: this ohmic contact is a drain | — |
| `voltage_class` | 91 | Marker: the transistors here are for 100 V | — |
| `resistor_mark` | 94 | Marker: this active area is a resistor | — |
| `boundary` | 99 | Outline of a cell | — |

### Films that you do not draw

The table goes from the top to the bottom. The mesa etch removes the AlGaN outside `active`.

| Film | Thickness | What it does |
| --- | --- | --- |
| Oxide above the top metal | 0.5 µm (assumed) | Protects the chip |
| Oxide between metal3 and metal4 | 0.5 µm (assumed) | Insulates the wires |
| Oxide between metal2 and metal3 | 0.5 µm (assumed) | Insulates the wires |
| Oxide between metal1 and metal2 | 0.5 µm (assumed) | Insulates the wires |
| Silicon nitride of a capacitor | 200 nm (assumed) | Lies only between metal1 and mim_top |
| Oxide below metal1 | 0.5 µm (assumed) | Insulates the wires from the transistors |
| AlGaN barrier | 15 nm | Creates the 2DEG in the GaN below it |
| GaN channel and buffer | 3.8 µm | The channel carries the current. The buffer separates it from the silicon. |
| AlN nucleation layer | 200 nm | Lets GaN grow on silicon |
| Silicon substrate | Not set | Carries all the other layers |

### Planned layers

These layers have a GDS number, but no design rules. DRC reports an error if you use one.

| Layer | GDS | What it is |
| --- | --- | --- |
| `deep_trench` | 11 | Deep trench isolation on SOI (v2) |
| `field_plate_1` | 40 | First field plate |
| `field_plate_2` | 41 | Second field plate |
| `field_plate_3` | 42 | Third field plate |
| `thin_film_resistor` | 45 | Thin-film resistor |
| `via_rdl` | 60 | Via from the top metal to the RDL |
| `rdl` | 61 | Thick redistribution layer |
| `bond_pad` | 63 | Pad for 3D bonding |
| `no_fill` | 92 | Marker: no metal fill here |
| `diode_mark` | 93 | Marker: Schottky barrier diode |

<!-- layer tables: end -->

The [process specification](docs/spec/process_spec.md) also lists a SiN film on the AlGaN. The process steps and the wire extraction do not have it yet, so it is not in the drawing or the tables.

The [design rules](docs/design_rules.md) give the process steps, and the smallest size and spacing on each layer. `tools/make_layer_stack.py` makes the drawings and the tables from the [layer map](tech/layermap.csv) and the [parameter files](params/README.md).

## Next steps

- **Learn:** do [Lab A](docs/labs/lab_a.md), device curves and parameter extraction. Then do [Lab B](docs/labs/lab_b.md), the inverter and the ring oscillator. [Labs C, D, and E](docs/labs/README.md) go from logic gates to a power converter that your own logic controls.
- **Design your own cell:** follow [one new circuit](examples/follower/README.md) from the schematic to a checked layout.
- **Draw in a window:** open the [schematic symbols](tech/xschem/README.md) in Xschem, and the [Pcells](pcells/README.md) in KLayout.
- **Look up a rule or a source:** read the [design rules](docs/design_rules.md) and the [device data](docs/target_devices.md).
- **Help:** read [CONTRIBUTING.md](CONTRIBUTING.md). The [limitations](docs/limitations.md) list the gaps that need work. Most of them need public data or a reviewer.

## License

| Paths | License |
|---|---|
| `docs/` | Creative Commons Attribution 4.0, see [LICENSE-docs](LICENSE-docs) |
| `models/mvsg/`, except `build.sh`, `make_variants.py`, and `README.md` | Educational Community License 2.0, see [models/mvsg/LICENSE](models/mvsg/LICENSE) |
| All other paths | Apache License 2.0, see [LICENSE](LICENSE) |

The data files hold numbers that we read from published papers, data sheets, and one thesis. The licenses above cover our files. They do not cover the publications, which keep their own copyright and terms. [data/README.md](data/README.md#sources-and-rights) has the details.

The tools in the container keep their own licenses. [docker/README.md](docker/README.md#licenses-of-the-tools) says where to find them.

## The no-NDA rule

> FreeGAN contains only public information. Do not contribute material that came from a non-disclosure agreement, a foundry PDK, a confidential document, or an internal company source. This includes numbers, rules, layouts, and model parameters. If you are not sure, ask before you submit.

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
