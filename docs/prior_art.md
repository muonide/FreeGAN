# Prior art

**Status:** Draft. The search ended on 2026-12-27.

This page compares FreeGaN with earlier work, and says what a paper about FreeGaN can claim.

## Result

The search found no openly licensed PDK for GaN transistor circuits that has transistor models, layout cells, DRC, and LVS. A paper can make this claim:

> To our knowledge, FreeGaN is the first openly licensed process design kit for GaN HEMT logic. It goes from published device curves to checked layout with open-source tools only.

The claim holds only when the repository is public.

## What FreeGaN cannot claim

| Claim | Why not |
|---|---|
| The first GaN PDK | imec, Intel, and the SMART-LEES program have GaN design kits. |
| The first GaN circuit design with open-source tools | `mahim2026rules` simulates a GaN circuit in ngspice. |
| The first simulation framework for this kind of GaN logic | `xie2023dtco` has one for the same MIT technology, with measured circuits up to 500 °C. |
| The first open PDK without silicon transistors | `ma2021igzo` is open, and it uses oxide thin-film transistors. |
| The first PDK for a process that nobody can order | ASAP7 and FreePDK did this for silicon. |

## Closest work

"Not stated" means that the text we read does not say it. The section "Limits of the search" says what we read.

| Work | Device | Open to all | Transistor models | DRC and LVS | Extraction | Corners | Tools |
|---|---|---|---|---|---|---|---|
| FreeGaN 0.1 preview | GaN HEMT logic | Planned | Yes | Yes | No | No | Open source |
| MIT framework, `xie2023dtco` | GaN HEMT logic | Not stated | Yes, checked against circuits | Not stated | Not stated | Not stated | Not stated |
| `mahim2026rules` | GaN HEMT circuits | Code only. The PDK is under an NDA. | Not released | Not stated | Not stated | Not stated | Open source |
| imec GaN-IC, `li2019ganonsoi` | GaN HEMT power ICs | No, it needs a license agreement | Yes | Yes ("verification") | Not stated | Not stated | Not stated |
| Intel, `bader2024designkit` | GaN and silicon on 300 mm wafers | Not stated | Yes | Not stated | Not stated | Not stated | Not stated |
| [SMART-LEES](https://briefs.techconnect.org/wp-content/volumes/TCB2016v4/pdf/953.pdf) | GaN and silicon | Given to research teams | Yes | Yes | [Mentioned](https://briefs.techconnect.org/wp-content/volumes/TCB2018v4/pdf/160.pdf) | Not stated | Commercial |
| [GaN-PDK](https://github.com/syyyyyriiiineeee/GaN-PDK) | GaN power chip | Public, but it has no license | Equations in Python | No | No | No | Python |
| `ma2021igzo` | Oxide thin-film transistors | Yes | Not found in the files | The README mentions them, but we did not find them in the files | Not found in the files | Not found in the files | Commercial |
| [OpenPDK](https://arxiv.org/abs/2612.38515) | Silicon CMOS, 180 nm to 28 nm | Yes | Yes | Yes | Not stated | Not stated | Commercial |

## Notes on the closest work

- **MIT framework.** This is the closest technical work. It uses the technology of our two transistors, and the same model, MVSG. Its simulated voltage swings are within 0.1 V of the measurement. We must cite it first, and we must not suggest that our circuit results are better.
- **GaN-PDK.** This repository calculates properties of a GaN chip from physical equations. It has no layout and no checks. It uses the name "GaN PDK" in public, so our claim must say what our kit contains.
- **OpenPDK.** This work makes synthetic PDKs so that people can publish circuits. The idea is close to ours, but it covers only silicon and needs commercial tools.
- **Intel.** A 2026 paper, `bader2026digital`, shows circuits with thousands of gates, made from standard cells, in a GaN and silicon process. A reader will compare our single inverter with it.

## What a journal paper needs

A new open kit is a contribution, but the first claim alone is thin for a journal. Earlier papers about PDKs also show that the kit works. `ma2021igzo` has a standard cell library and a 32-bit adder. ASAP7 has cell libraries.

FreeGaN has no wafer, so it needs another kind of evidence. This question would make the paper stronger:

> How well can a PDK from public data predict circuits that it did not use?

These steps answer it:

1. Predict published circuits of the same MIT process that the fit did not use. The inverters and the ring oscillators are the first candidates.
2. Give the error, and the part of it that comes from each assumed value.
3. Show the effect of corners and wiring on the result.
4. Add a few logic cells and one larger circuit.

## Limits of the search

- **Sources:** OpenAlex, Crossref, Zenodo, GitHub, GitLab, and general web search. We also followed the papers that cite `xie2023dtco`, `yuan2022ring`, `bader2024designkit`, and `ma2021igzo`.
- **Not searched:** Google Scholar, patents, and work in other languages.
- **Abstract only:** the IEEE papers and OpenPDK. For `xie2023dtco`, we also read a summary of the paper in a set of MIT slides. Someone with library access must read `xie2023dtco`, `bader2024designkit`, and `li2019ganonsoi` in full before we submit a paper.
- **GitHub:** the search covers names, descriptions, and README files, not the code.
- **Time:** repeat the search in the week before a submission. OpenPDK and `mahim2026rules` are both from the last months of 2026.

Search terms: "GaN PDK", "gallium nitride PDK", "GaN process design kit", "GaN design kit logic", "HEMT design kit", "GaN standard cell library", "GaN parasitic extraction", "GaN process variation logic", "open-source process design kit", "predictive process design kit", "MVSG", "GaN HEMT ngspice", and "GaN HEMT KLayout".
