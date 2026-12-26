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
| Compact model | ASM-HEMT or MVSG | OPEN (Phase 2 decision) |
| Operating temperature | −40 °C to 150 °C (proposed) | OPEN |
| Logic supply voltage | TBD | OPEN |
| Max gate voltage | TBD from public e-mode data | OPEN |

## Items Phase 1 needs

This list holds every OPEN item that blocks Phase 1. Gate 0 requires that this list is empty.

The values below are proposals. The items stay OPEN until the owner accepts or changes them. The proposals cover only the v0.1 preview: one low-voltage e-mode HEMT and one d-mode HEMT for logic. The higher voltage classes stay OPEN and do not block the preview.

| Item | Why Phase 1 needs it | Proposed value | Reason and public source |
|---|---|---|---|
| Logic supply voltage | Task 1.4 needs it for the data sheet of the logic HEMT. | 5 V | It is below the 6 V gate limit of a commercial e-mode part [1]. A p-GaN logic process works at 5 V to 6 V [2]. A published inverter with e-mode and d-mode HEMTs uses 3 V [3], so 3 V is the alternative. |
| Voltage classes (logic class only) | Task 1.4 chooses the target devices by voltage. | 15 V maximum V_DS, for both HEMTs | It is the rating of a commercial low-voltage e-mode part [1], and three times the proposed supply. |
| Operating temperature | Task 1.1 collects data over the temperature range. | −40 °C to 150 °C | It is the junction temperature range of the same part [1]. The inverter in [3] has data from 25 °C to 200 °C, so data below 25 °C will be harder to find. |

Sources:

1. [EPC2040 datasheet](https://epc-co.com/epc/documents/datasheets/EPC2040_datasheet.pdf), maximum ratings.
2. `li2021rtl` in `provenance/sources.bib`, Section 3: inverter at 6 V, comparator from 5 V.
3. `jia2021edinverter` in `provenance/sources.bib`, Section 3.2 and Table 3.

## Other OPEN items

These items do not block Phase 1. This is also a proposal.

| Item | When it closes |
|---|---|
| Epi stack thicknesses | Phase 1, task 1.3 |
| Max gate voltage | Phase 1, from the public e-mode data of task 1.1 |
| Compact model | Phase 2 |
| Minimum feature size | Phase 3 |
| Metal levels | Phase 3 |
| Field plate layers | Phase 3 |
| Logic style | Phase 5 |
| 3D bond pitch | Phase 8 |
