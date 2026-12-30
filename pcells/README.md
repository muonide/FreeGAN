# Pcells

`freegan_pcells.py` holds the parameterized layouts of the two logic HEMTs, `hemt_e` and `hemt_d`, of the 100 V power HEMT, `hemt_p`, of the resistor `res_2deg`, of the capacitor `cap_mim`, and of a bond pad, `pad`. Phase 4 adds the other devices.

A script can place them, as in [your own cell](../examples/follower/README.md). You can also place them in the KLayout window.

## Open the KLayout window

The tool container has no screen. If you start the window in the container of the quick start, the command prints nothing and never ends. Use one of these ways instead.

**Linux:** give the container your screen. Run these commands on your computer, from the top of the repository:

```bash
xhost "+si:localuser:$(id -un)"
docker run --rm -it --user "$(id -u):$(id -g)" -v "$PWD:/work" \
  -e DISPLAY -e QT_QPA_PLATFORM=xcb -v /tmp/.X11-unix:/tmp/.X11-unix \
  "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)" \
  klayout -e -l tech/freegan.lyp -rm pcells/freegan_pcells.py
```

We tested the second command with a virtual X11 screen, not yet on a desktop.

**macOS and Windows:** install [KLayout](https://www.klayout.de/build.html), version 0.30.14, as in the container. Then start it from the top of the repository. We have not tested this yet.

```bash
klayout -e -l tech/freegan.lyp -rm pcells/freegan_pcells.py
```

To place a device:

1. Use File > New Layout, and give the top cell the name of your subcircuit.
2. Use Edit > Instance, and choose the library `FreeGAN`.
3. Choose a device, and set its sizes.

If you see only empty boxes, use Display > Full Hierarchy. Save the layout as a GDS file in `build/`, and then [check it](../tech/README.md#check-a-layout) in the container.

## Sizes of the transistors

| Parameter | Meaning | Range for logic | Range of `hemt_p` |
|---|---|---|---|
| `wf` | Width of one finger | 2 µm to 200 µm | 6 µm to 100 µm |
| `nf` | Number of fingers | 1 to 50 | 1 to 50 |
| `l` | Gate length | 0.5 µm to 10 µm | 0.5 µm to 3 µm |
| `lgs` | Gate-to-source spacing | 1 µm to 5 µm | 0.75 µm to 2 µm |
| `lgd` | Gate-to-drain spacing | 1.5 µm to 10 µm | 4 µm to 10 µm |
| `wbar` | Width of the metal bars for the source and the drain | 0.5 µm to 20 µm | 0.5 µm to 100 µm |

The Pcell rounds each size to the 0.05 µm grid and moves it into its range. The lower limits are design rules. The upper limits are a choice, not a physical limit.

## Sizes of the resistor, the capacitor, and the pad

| Pcell | Parameter | Meaning | Range |
|---|---|---|---|
| `res_2deg` | `w` | Width | 2 µm to 100 µm |
| | `l` | Length between the contacts | 2 µm to 1000 µm |
| `cap_mim` | `w` and `l` | Sides of the top plate | 5 µm to 200 µm |
| `pad` | `size` | Side of the opening. The metal is 10 µm larger. | 80 µm to 200 µm |
| | `four` | The chip has four metals. Turn it on if the chip uses metal3 or metal4. | Off or on |

In a script, `resistor_bars` and `capacitor_bars` give the place of each terminal. [passives.md](../docs/passives.md) says how to choose the sizes.

## The range of the models

The logic models are fitted to `l` = `lgs` = `lgd` = 2 µm. `hemt_p` is fitted to `l` = 1.3 µm, `lgs` = 0.75 µm, and `lgd` = 4 µm. The Pcell allows other sizes, because a layout can be legal without a valid model. For such a size, the name of the Pcell shows `MODEL NOT FITTED`, and the DRC deck gives a `FIT` warning.
