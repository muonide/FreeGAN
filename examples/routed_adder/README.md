# Routed 8-bit adder

The same function as [the adder that we drew by hand](../adder/README.md), but here the tools do the work. The input is one line of Verilog, and the output is a layout that passes DRC and LVS.

![Layout of the routed adder](routed_adder.png)

| File | Content |
|---|---|
| `adder.v` | The adder in Verilog |
| `simulate.py` | The simulation, with the wires of the layout |
| `results.csv` | The result of the simulation |

## Run it

First compile the model, as in the [quick start](../../README.md#quick-start). Run the commands from the top of the repository, in the container. The first command takes a few seconds, and the second one about 30 seconds:

```bash
platform/place_and_route.py examples/routed_adder/adder.v adder8
examples/routed_adder/simulate.py build/mvsg
```

The output is:

```text
adder8: 368.0 um x 436.8 um
DRC: clean
LVS: match
Cells: 74
Static power: 0.154 W
Longest path: 10.02 ns
works=True delay_ns=7.01 power_mW=152.0
```

Open `build/adder8/adder8.gds` in KLayout to see the layout. `build/adder8/adder8.txt` has each step of the longest path. [platform/README.md](../../platform/README.md) explains the flow.

## Compare it with the adder drawn by hand

Both columns are for typical transistors at 25 °C.

| | By hand | By the tools |
|---|---|---|
| Size | 307 µm × 439 µm | 368 µm × 437 µm |
| Area | 0.135 mm² | 0.161 mm² |
| Transistors | 216 | 221 |
| Delay of the carry, simulation | 8.1 ns | 7.0 ns |
| Longest path, timing analysis | 11.6 ns | 10.0 ns |
| Static power, simulation | 178 mW | 152 mW |
| Largest drop of the supply | 0.04 V | 0.01 V |

- **The area is 19 % larger.** The flow leaves 40 % of the rows empty, so that it also works for larger blocks. With `--utilization 70`, the adder has 0.139 mm², which is only 3 % more than by hand.
- **The delay is shorter and the power is lower.** This comes from the logic, not from the layout. We drew eight equal rows of nine NOR gates. Yosys looked at all eight bits together, and found a circuit with fewer gates in the path of the carry.
- **The voltage drop is smaller**, because the supply lines use the thick metal4. The adder drawn by hand has metal1 and metal2 only.

## Things to try

- Change `--utilization` to 50 or to 80. How do the size and the delay change?
- Write `a - b` in the Verilog file, or a larger adder. How much power does one more bit need?
- Use `--library ss_150C`. How much slower is the adder in the slow corner at 150 °C?

## Limits

- **These numbers are predictions.** Nobody has made this circuit.
- **The simulation has the resistance of the signal wires, but not of the supply lines.** OpenROAD calculates the voltage drop on its own.
- **Another version of the tools can give another layout.** The results then change a little.
