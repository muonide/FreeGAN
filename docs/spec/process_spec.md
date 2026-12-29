# FreeGAN process specification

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
| Voltage classes | Set by L_GD as a Pcell parameter; range from compact logic to about 650 V. Logic class: 15 V maximum V_DS | FIXED (values of the higher classes OPEN) |
| Epi stack | AlN nucleation / strain-relief buffer / C-doped GaN buffer / GaN channel / AlGaN barrier / p-GaN cap / SiN | FIXED (thicknesses OPEN) |
| Minimum feature size | 0.5 µm | FIXED |
| Metal levels | 4 plus thick RDL | FIXED |
| Field plates | Stacked gate and source field plates | FIXED (layers OPEN) |
| 3D bond layer | Pads or microbumps on the RDL; pitch coarser than Si hybrid bonding | FIXED (pitch OPEN) |
| Logic style | DCFL or resistor-load | OPEN (Phase 5 decision) |
| Compact model | MVSG_CMC, see [decision 0003](../decisions/0003-compact-model.md) | FIXED |
| Operating temperature | −40 °C to 150 °C | FIXED |
| Logic supply voltage | 5 V | FIXED |
| Max gate voltage | Draft: 6 V for the logic HEMTs, and 7 V for the 100 V HEMT | OPEN |

## Items Phase 1 needs

This list holds every OPEN item that blocks Phase 1. Gate 0 requires that this list is empty.

The list is empty for the v0.1 preview, which has one low-voltage e-mode HEMT and one d-mode HEMT for logic. The owner fixed the last three items on 2026-12-26. The section "Reasons for the fixed values" gives the sources.

The higher voltage classes stay OPEN. They do not block the preview, but task 1.4 needs them before it can define the power devices.

## Reasons for the fixed values

| Item | Value | Reason and public source |
|---|---|---|
| Logic supply voltage | 5 V | It is below the 6 V gate limit of a commercial e-mode part [1]. A p-GaN logic process works at 5 V to 6 V [2]. A published inverter with e-mode and d-mode HEMTs uses 3 V [3]. |
| Logic voltage class | 15 V maximum V_DS, for both HEMTs | It is the rating of a commercial low-voltage e-mode part [1], and three times the supply. |
| Operating temperature | −40 °C to 150 °C | It is the junction temperature range of the same part [1]. The inverter in [3] has data from 25 °C to 200 °C, so data below 25 °C will be harder to find. |
| Minimum feature size | 0.5 µm | It is the resolution of i-line lithography, about 0.44 µm, rounded up. It is an estimate, see [the design rules](../design_rules.md). |
| Metal levels | 4 plus thick RDL | The owner chose four metals on 2026-12-26, to give large circuits more wiring. The published logic process has two. |

Sources:

1. [EPC2040 datasheet](https://epc-co.com/epc/documents/datasheets/EPC2040_datasheet.pdf), maximum ratings.
2. `li2021rtl` in `provenance/sources.bib`, Section 3: inverter at 6 V, comparator from 5 V.
3. `jia2021edinverter` in `provenance/sources.bib`, Section 3.2 and Table 3.

## Other OPEN items

These items do not block the v0.1 preview. The closing phases are a proposal.

| Item | When it closes |
|---|---|
| Higher voltage classes (values) | Phase 1, task 1.4, before the power devices |
| Epi stack thicknesses | Phase 1, task 1.3. [Target devices](../target_devices.md#layers) has the draft values. |
| SiN film on the AlGaN | Not decided. The epi stack lists it, but the process steps, the models, and the wire extraction do not have it. |
| Max gate voltage | Phase 1, from the public e-mode data of task 1.1. The draft for logic is the rating of a commercial part, `rating.vgs_max` in `params/logic_hemt.yaml`. The draft for 100 V is in [power_device.md](../power_device.md#how-to-use-it). |
| Field plate layers | Phase 3 |
| Logic style | Phase 5 |
| 3D bond pitch | Phase 8 |
