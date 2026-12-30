# Wire extraction

The transistor models describe the transistors only. In a real circuit, the wires and the gate lines also have a capacitance, and each stage must charge it. The scripts in `tech/pex/` find this capacitance from the layout and add it to the netlist.

## Run it

Start with the layout and the schematic of a cell. Run the commands from the top of the repository, in the [FreeGAN container](../docker/README.md).

```bash
cell=examples/inverter/inverter
mkdir -p build
klayout -b -r tech/lvs/freegan.lvs -rd input=$cell.gds -rd schematic=$cell.cir \
  -rd report=build/cell.lvsdb -rd netlist=build/cell.cir
klayout -b -r tech/pex/dump_nets.py -rd lvsdb=build/cell.lvsdb -rd output=build/cell.json
tech/pex/solve_capacitance.py build/cell.json build/cell.cir build/cell_wires.cir
```

The result is the extracted netlist with a capacitor between each pair of nets. The net `SUB` is the silicon substrate. Connect it to ground.

The inverter takes about 15 seconds, and the 7-stage ring oscillator takes about 5 minutes. A flip-flop with 20 transistors takes about 20 minutes. For a larger circuit, you can extract one part and use it many times, as in [the adder](../examples/adder/README.md). [Place and route](../platform/README.md) uses a faster method, with a table that this solver makes.

## How it works

1. `dump_nets.py` reads the LVS report, and writes the boxes of each net on each layer.
2. `solve_capacitance.py` puts the boxes on a grid, and solves the Laplace equation in three dimensions. One net gets 1 V, and all other nets get 0 V. The charge on each net is the capacitance.
3. The model cards already have the capacitance between the terminals of a transistor. So the script solves the problem again with the transistors alone, and subtracts the result. It keeps the full capacitance to the substrate, because the cards do not have it.

`params/metal_stack.yaml` has the heights and the permittivities.

## Accuracy

`tests/pex/run_pex.py` checks the solver.

- For a large plate on metal1 or on metal4, the capacitance per area agrees with the formula within 1 %.
- For the inverter, a grid of 0.25 µm instead of 0.5 µm changes the total by 2 %.

The input is less certain than the solver. The published process does not give the thickness of its oxides. `--set` changes a value of the stack:

```bash
tech/pex/solve_capacitance.py build/cell.json build/cell.cir build/cell_wires.cir \
  --set oxide1=0.3 --set oxide2=0.3
```

## Result for the ring oscillator

| Wires | Delay of one stage at 5 V and 25 °C |
|---|---|
| None | 0.164 ns |
| Oxides of 0.3 µm | 0.194 ns |
| Oxides of 0.5 µm, the typical value | 0.191 ns |
| Oxides of 1 µm | 0.189 ns |

The wires make the ring 16 % slower. The oxides matter little, because most of the capacitance goes through the 4 µm of GaN to the substrate, and not between two metals.

`examples/ring_oscillator/` has the three netlists.

## Limits

- **No wire resistance.** The wires of these cells are short and wide. For example, 40 µm of metal1 at a width of 2 µm has about 2 Ω, and the on-resistance of the switch is about 190 Ω. Long wires need a resistance. The [adder](../examples/adder/README.md) adds it for its supply lines, in its own script.
- **The oxide thickness is an assumption.** The cross-section in `xie2023dtco`, Fig. 1(b), shows about 0.4 µm to 0.5 µm of oxide between the ohmic metal and the metal above it. We read this by eye after we made the prediction, and it agrees with our 0.5 µm.
- **The substrate is an ideal ground.** Real silicon has a resistance.
- **Metal3 and metal4 are assumptions.** The published process has two metals. The script adds the oxide of the upper metals only if the layout uses them. So it treats a single cell without metal3 and metal4 as a chip with two metals.
- **Vias have no resistance.** We found no public value.
- **Rectangles only.** The scripts stop at a shape with another angle.
