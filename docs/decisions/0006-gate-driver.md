# 0006: Supply and circuit of the gate driver

## Status

Proposed, 2026-12-27. The numbers are from the model card of 2026-12-28, with the resistance of the metal. The decision is the same as with the first card.

## Context

The kit needs a gate driver for the 100 V transistor `hemt_p`, from the transistors of the 5 V logic. A student must be able to follow the circuit. The threshold voltage of `hemt_p` is 2.3 V, and it can be up to 2.9 V. So 5 V leaves little margin.

Three limits apply:

- the gate of `hemt_p`: 7 V, from `millesimo2021tdgb`
- the gates of the logic transistors: −4 V to 6 V, from `epc2040datasheet`
- the drains of the logic transistors: 15 V, from the process specification

We simulated a 1 mm transistor at 50 V and 50 mA. The simulation has the metal of this transistor, but not the wires of the driver. The slowest case has slow transistors at 150 °C, supplies 5 % too low, and a threshold voltage of `hemt_p` that is 0.57 V too high.

| Circuit | Supply | Drain voltage when on, typical | Slowest case | Delay to turn on, typical | Slowest case | Power when off, typical |
|---|---|---|---|---|---|---|
| Two inverters | 5 V | 0.60 V | **50 V, does not switch** | 4.4 ns | — | 24 mW |
| Two inverters | 6 V | 0.50 V | 1.10 V | 4.3 ns | 17.0 ns | 28 mW |
| Two inverters | 6.5 V | 0.47 V | 0.96 V | 4.3 ns | 16.7 ns | 30 mW |
| With a follower | 6.5 V | 0.48 V | 0.99 V | 2.7 ns | 14.1 ns | 30 mW |

`libs/power/compare_options.py` makes this table. The follower is an e-mode transistor that pulls the output up. An inverter with the same supply drives its gate.

## Decision

- **The driver has its own supply of 6.5 V, ± 5 %.** With 5 V, the power transistor does not turn on in the slowest case. 6 V also works, but 6.5 V gives a lower on-resistance and more current. The highest supply, 6.83 V, is still below 7 V.
- **The logic stays at 5 V.** The first stage has the 5 V supply, so no gate in the driver sees 6.5 V.
- **The driver is two inverters.** The follower makes the typical delay 1.6 ns shorter, and the slowest delay 2.6 ns shorter. It stops one threshold voltage below the supply, close to the voltage at which `hemt_p` switches. But it puts −4.4 V between its gate and its source in the slowest case, beyond the limit of −4 V.

## Consequences

- A converter with this driver needs two supplies, 5 V and 6.5 V. The 5 V supply must come first. Without it, the power transistor turns on.
- The driver takes about 30 mW while the switch is off, because the load of the second stage is always on. A bootstrapped e-mode pull-up can avoid most of this power, but it needs a capacitor and a diode. The kit has no rules for them yet.
- Only 0.17 V is left between the highest supply and the limit of the gate. A supply with a larger tolerance needs a lower nominal value, for example 6 V.
