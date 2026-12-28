# Lab E: Answers

Try the questions of [Lab E](lab_e.md) first.

## Step 1, the calculation

| Value | Calculation | Result | Simulation in step 4 |
|---|---|---|---|
| Output voltage | 24 V ÷ (1 − 0.5) | 48 V | 47.3 V |
| Power to the load | (48 V)² ÷ 2700 Ω | 0.85 W | 0.83 W |
| Mean inductor current | 0.85 W ÷ 24 V | 36 mA | 35.7 mA |
| Rise of the inductor current | 24 V × 0.5 µs ÷ 680 µH | 18 mA | |
| Highest inductor current | 36 mA + 9 mA | 45 mA | 43.8 mA |

## Step 2, the netlist

```spice
Xff d clk q vdd gnd sub dff_x1
Xinv q d vdd gnd sub inv_x1
Xnor q stop pwm vdd gnd sub nor2_x1
```

- `d` is always the opposite of `q`, so `q` changes at each rising edge of the clock. Two edges make one period of `q`, so `q` has half of the clock frequency.
- `pwm` is high if neither `q` nor `stop` is high.

The two inputs of the NOR gate can change places. A NOR gate with `d` and `stop` also works, see question 7.

## Question 1

The flip-flop looks only at the rising edges of the clock. It does not matter when the clock goes low. The time between two rising edges is always one clock period, so `pwm` is high for one clock period, and low for the next one.

## Question 2

24 V ÷ (1 − 0.3) = 34 V. With a direct connection, each error of the clock becomes an error of the output voltage.

## Question 3

The rectifier takes about 0.5 V while it carries the current. The on-resistance of the switch and the resistance of the winding also take some voltage from the inductor, here about 0.1 V to 0.2 V each.

## Question 4

The load is a resistor, so its power is Vout² ÷ R. Half of the voltage gives a quarter of the power.

The formula gives 24 V for an input of 12 V, and the simulation gives 23.5 V. The missing 0.5 V is a larger part of 24 V than 0.7 V is of 48 V. The voltage over the rectifier stays almost the same, so a converter with a low voltage loses a larger part of its power there.

## Question 5

25 mW ÷ 3.5 mW = 7. So on average, about seven outputs of normal size are low.

This is a good estimate. The flip-flop, the inverter, and the NOR gate have eight gates of normal size, and one clock inverter that is three times larger, which counts like three. Together they count like 11 gates. If each output is low for about half of the time, 5 or 6 of them are low. The gate currents and the short time of each edge add a little more. The real circuit has about 7.

## Question 6

| Part | Now | Ten times the power |
|---|---|---|
| Load | 828 mW | 8280 mW |
| Logic | 25 mW | 25 mW |
| All other losses | 42 mW | 423 mW |
| Efficiency | 92.4 % | 8280 ÷ (8280 + 25 + 423) = 94.9 % |

The logic has the same cost for a small and a large converter. So it hurts a small converter most. This is why the logic on a GaN chip is as small as possible, and why many products put the complex control on a silicon chip.

## Question 7

The test of step 3 finds no difference: `pwm` still has 1 MHz, is high for 50 %, and obeys `stop`. The signal `d` is the opposite of `q`, so `pwm` is only shifted by half of its period. LVS says `LVS: no match`, because the NOR gate is connected to another net.

So a test of the function and LVS answer two different questions. The first one asks: "Does this circuit do its job?" LVS asks: "Is this the circuit on the chip?" You need both.

## Question 8

The capacitor needs the charge 100 nF × 48 V = 4.8 µC in each case. In 2 ms, this is a mean current of 2.4 mA. In 0.2 ms, it is 24 mA. The inductor must carry this current in addition to the current for the load, and it must carry about twice the output current, because the output gets current only while the switch is off.

With a rise in 1 µs, nothing limits the current, except the inductor and the largest current of the transistor. Then the inductor holds a lot of energy, and it pushes the output far above 48 V.

## Question 9

The energy comes from the input. In each period, the current in the inductor rises while the switch is on, and the inductor brings its energy to the capacitor when the switch turns off. The rectifier lets no current flow back. Without a load, nothing takes the energy out of the capacitor. So the voltage rises a little in each period.

The formula of step 1 does not help here. It is only true if the inductor current never falls to zero in a period.

A real converter measures its output voltage, and stops the switch when the voltage is too high. A part that conducts at a high voltage, a Zener diode, can protect the output.

## Question 10

The flip-flop waits for the next rising edge of the clock, which never comes. So `pwm` stays high, and the switch stays on. The inductor now lies between 24 V and the ground all the time. Its current rises by 24 V ÷ 680 µH = 35 mA in each microsecond. After some microseconds, it is far above 50 mA, and only the transistor limits it. In the simulation of the kit, it reaches 288 mA after 8 µs, and the transistor turns 11 W into heat.

If `stop` goes high in time, `pwm` goes low, and the switch turns off. This is why the signal is important. But somebody, or some circuit, must notice the problem first.
