# 8-bit adder

An adder with 216 transistors. It is the largest circuit of FreeGAN, and it shows how the voltage drop in the supply lines and the temperature affect a real block.

![Layout of the adder](adder.png)

| File | Content |
|---|---|
| `adder.py` | The script that draws the layout and writes the schematic |
| `adder.gds`, `adder.cir` | The layout and the schematic. They pass DRC and LVS. |
| `full_adder_wires.cir` | One bit, with the capacitance of its wires |
| `simulate.py` | The simulation, with the wires and the resistance of the supply lines |
| `results.csv` | The results of all 13 cases |
| `adder.v` | The same circuit in Verilog |
| `timing.py` | The timing analysis with OpenSTA |

Each row is one bit, with nine NOR gates. The carry goes from the bottom row to the top row. The block is 307 µm wide and 439 µm high.

## Result

The simulation adds 255 and 0, and then the carry input changes. The carry must go through all eight bits, which is the slowest case for the carry input.

| Corner | Temperature | Delay | Current at 5 V | Largest drop in one supply line |
|---|---|---|---|---|
| Typical | −40 °C | 5.2 ns | 57 mA | 0.06 V |
| Typical | 25 °C | 8.1 ns | 36 mA | 0.04 V |
| Typical | 150 °C | 15.6 ns | 18 mA | 0.02 V |
| Fast | −40 °C | 3.6 ns | 93 mA | 0.09 V |
| Slow | 150 °C | 28.4 ns | 9 mA | 0.01 V |
| Weak switch, strong load | 150 °C | 12.3 ns | 32 mA | 0.03 V |

The adder gives the correct result in all 13 cases. With the supply lines of the layout, the output low is 0.74 V or less.

These numbers are predictions. No one has made this circuit. In the model, the delay grows a little too fast with temperature, so the real delay at 150 °C is probably shorter. The [prediction tests](../../validation/README.md) explain this.

## The supply lines

A GaN gate without a p-type transistor draws current all the time. The adder uses 178 mW at 25 °C, also when nothing changes. All of this current flows through the supply lines, so their resistance matters.

`yuan2022thesis`, Section 5.2, describes a published computer with 1,110 transistors that did not work because of this voltage drop. So the simulation has the resistance of each piece of the supply lines.

| Vertical supply lines | Corner | Drop of the supply | Rise of the ground |
|---|---|---|---|
| 20 µm, on both sides | Typical, 25 °C | 0.04 V | 0.04 V |
| 5 µm, on both sides | Typical, 25 °C | 0.13 V | 0.13 V |
| 5 µm, on one side | Typical, 25 °C | 0.26 V | 0.27 V |
| 5 µm, on one side | Fast, −40 °C | 0.68 V | 0.70 V |

The layout has lines of 20 µm on both sides. With thin lines on one side, the adder still works, but the drop uses a large part of the noise margin. A larger block needs more metal.

## Run it

First compile the model, as in the [quick start](../../README.md#quick-start). Run the commands from the top of the repository, in the container.

```bash
examples/adder/simulate.py build/mvsg --first
examples/adder/timing.py
```

The first command simulates the typical case only. Without `--first`, it simulates all 13 cases and writes `results.csv`.

## Compare with the timing analysis

OpenSTA adds the delays of the gates from the [timing file](../../libs/stdcell/README.md). This takes a second. The simulation takes about a minute.

| Path, typical, 25 °C | OpenSTA | Simulation |
|---|---|---|
| Carry input to the last output, `s[7]` or `co` | 10.5 ns | 8.1 ns |
| Longest path, from `b[0]` to `s[7]` | 11.6 ns | Not simulated |

OpenSTA gives a delay that is 30 % longer. In the slow corner at 150 °C, it is 39 % longer, and in the fast corner at −40 °C 28 % longer. This is on the safe side. The input capacitance in the timing file is an average over a complete edge, and this causes at least a part of the difference.

## Limits

- **The wires come from one row.** We extracted one bit with its wires, and used it eight times. The capacitance between two rows is not in the simulation, except for the carry wire.
- **The signal wires have no resistance.** Only the supply lines have it.
- **The simulation does not include self-heating of the block.** 178 mW on this small area can warm the chip.
