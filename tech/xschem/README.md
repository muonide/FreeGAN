# Schematic symbols

`freegan/` holds a symbol for each device: the transistors `hemt_e`, `hemt_d`, and `hemt_p`, the resistor `res_2deg`, and the capacitor `cap_mim`. `xschemrc` holds the settings of [Xschem](https://xschem.sourceforge.io/stefan/index.html), the program that draws the schematics.

## Open the window

The tool container has no screen of its own. On Linux, give it your screen. Run these commands on your computer, from the top of the repository:

```bash
xhost "+si:localuser:$(id -un)"
docker run --rm -it --user "$(id -u):$(id -g)" -v "$PWD:/work" \
  -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
  "ghcr.io/muonide/freegan-tools:$(docker/image_tag.sh)" \
  xschem --rcfile tech/xschem/xschemrc examples/follower/follower.sch
```

We tested the second command with a virtual X11 screen, not yet on a desktop. We have no tested way for macOS and Windows yet. There, write the netlist in a text editor.

## Draw a cell

1. Press Insert, and choose a transistor from `freegan/`.
2. Select it, and press Q to change its sizes. Start with a width of 6 µm or more for each finger, and keep `l`, `lgs`, and `lgd`.
3. Add a port for each signal and supply, and one with the name `sub`. Use `ipin.sym`, `opin.sym`, and `iopin.sym` from `devices/`.
4. Connect the substrate terminal of each transistor to `sub`. It is the pin on the right side.
5. Save the schematic. Its file name becomes the name of the subcircuit.

The Netlist button writes the netlist to `build/`. [Your own cell](../../examples/follower/README.md) shows the command for it, and the next steps.

The substrate terminal of the resistor and the capacitor is also on the right side. The top terminal of the capacitor is its top plate, on metal2.

A solid channel in the symbol means that the transistor is on at 0 V. An interrupted channel means that it is off. Two lines at the drain mark the 100 V transistor.
