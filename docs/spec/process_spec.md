# FreeGaN process specification

**Status:** Draft template. The owner completes it before Gate 0.

This document describes a predictive process. It is not a real fab process.

Every item is **FIXED** or **OPEN**. Change a FIXED item only with a decision record in `docs/decisions/`.

## Process items

| Item | Value | Status |
|---|---|---|
| Substrate | Bulk GaN-on-Si, 200 mm | FIXED |
| Isolation | Mesa or implant on bulk; SOI with deep trench isolation is v2 | FIXED |
| Main switch | E-mode p-GaN gate HEMT | FIXED |
| Second device | D-mode HEMT | FIXED |
| Other devices | Schottky barrier diode, 2DEG resistor, thin-film resistor, MIM capacitor | FIXED |
| Voltage classes | Set by L_GD as a Pcell parameter; range from compact logic to about 650 V | FIXED (values OPEN) |
| Epi stack | AlN nucleation / strain-relief buffer / C-doped GaN buffer / GaN channel / AlGaN barrier / p-GaN cap / SiN | FIXED (thicknesses OPEN) |
| Minimum feature size | 0.35–0.6 µm class | OPEN |
| Metal levels | 3–4 plus thick RDL | OPEN |
| Field plates | Stacked gate and source field plates | FIXED (layers OPEN) |
| 3D bond layer | Pads or microbumps on the RDL; pitch coarser than Si hybrid bonding | FIXED (pitch OPEN) |
| Logic style | DCFL or resistor-load | OPEN (Phase 5 decision) |
| Compact model | MVSG_CMC, see [decision 0003](../decisions/0003-compact-model.md) | FIXED |
| Operating temperature | −40 °C to 150 °C (proposed) | OPEN |
| Logic supply voltage | TBD | OPEN |
| Max gate voltage | TBD from public e-mode data | OPEN |

## Items Phase 1 needs

This list holds every OPEN item that blocks Phase 1. Gate 0 requires that this list is empty.

The list below is a proposal. The owner confirms it or changes it.

| Item | Why Phase 1 needs it |
|---|---|
| Voltage classes (values) | Task 1.4 chooses the target devices by voltage. |
| Operating temperature | Task 1.1 collects data over the temperature range. |
| Logic supply voltage | Task 1.4 needs it for the data sheet of the logic HEMT. |

## Other OPEN items

These items do not block Phase 1. This is also a proposal.

| Item | When it closes |
|---|---|
| Epi stack thicknesses | Phase 1, task 1.3 |
| Max gate voltage | Phase 1, from the public e-mode data of task 1.1 |
| Minimum feature size | Phase 3 |
| Metal levels | Phase 3 |
| Field plate layers | Phase 3 |
| Logic style | Phase 5 |
| 3D bond pitch | Phase 8 |
