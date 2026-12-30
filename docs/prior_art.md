# Prior art

**Status:** Draft. The logic search ended on 2026-12-27, and the power search ended on 2026-12-28.

This page compares FreeGAN with earlier work, and says what a paper about FreeGAN can claim.

## Result

Two searches, one for logic and one for power, found no openly licensed PDK for GaN transistor circuits that has transistor models, layout cells, DRC, and LVS. A paper can make this claim:

> To our knowledge, FreeGAN is the first openly licensed process design kit for GaN HEMT integrated circuits that has transistor models, layout cells, DRC, and LVS. It covers 5 V logic and, as a draft, a 100 V power transistor.

Keep all three limits in the claim:

- **"Openly licensed."** Closed GaN power kits exist, and a university can get at least one of them after it signs an agreement.
- **The list of parts.** Open GaN transistor models exist, and a public repository already uses the name "GaN-PDK".
- **"As a draft."** The model of the power transistor joins data from different transistors. It has no corners. It failed its only [test against published circuits](../validation/gate_driver.md): 3 of 7 values were inside the limits.

The claim holds only when the repository is public.

## What "open" means here

| Term | Meaning | Example |
|---|---|---|
| Openly licensed | Anyone can use, change, and share the files. A license file says so. | FreeGAN, when it is public |
| Public, no license | Anyone can read the files, but nobody has permission to change or share them. | GaN-PDK on GitHub |
| Free download, restricted | The files cost nothing, but the terms limit their use. | Wolfspeed's models of silicon carbide parts |
| Under an agreement | The user must sign a license agreement or an NDA first. | imec GaN-IC |

## What FreeGAN cannot claim

| Claim | Why not |
|---|---|
| The first GaN PDK | imec, Intel, X-FAB, the National Research Council of Canada (NRC), and the SMART-LEES program have GaN design kits. |
| The first PDK for GaN power circuits | imec has one for 200 V and 650 V, and X-FAB has one for 100 V to 650 V. |
| The first open GaN transistor model | MVSG and ASM-HEMT have public source code, and other GaN models on GitHub have an MIT license. |
| The first open GaN converter design | Openly licensed converter boards exist, such as [pmod-power-half-bridge](https://github.com/cajt/pmod-power-half-bridge). They use finished transistors, not a chip layout. |
| The first course on GaN chip design | Courses exist, and one uses a foundry's kit up to a tape-out. See "Teaching material". |
| The first GaN circuit design with open-source tools | `mahim2026rules` simulates a GaN circuit in ngspice. |
| The first simulation framework for this kind of GaN logic | `xie2023dtco` has one for the same MIT technology, with measured circuits up to 500 °C. |
| The first prediction of circuits in this process | `xie2023dtco` and `yuan2022thesis` compare simulated and measured inverters, ring oscillators, and flip-flops. |
| The first open PDK without silicon transistors | `ma2021igzo` is open, and it uses oxide thin-film transistors. |
| The first PDK for a process that nobody can order | ASAP7 and FreePDK did this for silicon. |

## Closest work

"Not stated" means that the text we read does not say it. The section "Limits of the search" says what we read.

| Work | Device | Open to all | Transistor models | DRC and LVS | Extraction | Corners | Tools |
|---|---|---|---|---|---|---|---|
| FreeGAN 0.1 preview | GaN HEMT logic, and a draft 100 V transistor | Planned | Yes. The logic models and the power model are checked against circuits. Many of their predictions fail. | Yes | Wire capacitance | Logic only | Open source |
| MIT framework, `xie2023dtco` | GaN HEMT logic | No files mentioned. It prints 12 parameters for each device. | Yes, checked against circuits | Not mentioned | Named as a need, not done | Not mentioned | Cadence Virtuoso |
| `mahim2026rules` | GaN HEMT circuits | Code only. The PDK is under an NDA. | Not released | Not stated | Not stated | Not stated | Open source |
| imec GaN-IC, `li2019ganonsoi` | GaN HEMT power ICs | No, it needs a [license agreement](https://europractice-ic.com/wp-content/uploads/2022/09/imec-GaN-EUROPRACTICE-v3-2023-09-08.pdf) | Yes | Yes ("verification") | Not stated | Not stated | Not stated |
| Intel, `bader2024designkit` | GaN and silicon on 300 mm wafers | Not stated | Yes | Not stated | Not stated | Not stated | Not stated |
| [X-FAB XG035](https://semiconductor-today.com/news_items/2025/sep/xfab-020925.shtml) | GaN HEMTs, 100 V to 650 V | Not stated. The PDK is for customers. | Not stated | Not stated | Not stated | Not stated | Not stated |
| [NRC GaN500, 2014](https://compoundsemiconductor.net/article/94489/National_Research_Council_of_Canada_announces_GaN_design_kit) | GaN HEMTs | Not stated | Not stated | Design rules in a manual | Not stated | Not stated | Commercial (Keysight ADS) |
| [SMART-LEES](https://briefs.techconnect.org/wp-content/volumes/TCB2016v4/pdf/953.pdf) | GaN and silicon | Given to research teams | Yes | Yes | [Mentioned](https://briefs.techconnect.org/wp-content/volumes/TCB2018v4/pdf/160.pdf) | Not stated | Commercial |
| [GaN-PDK](https://github.com/syyyyyriiiineeee/GaN-PDK) | GaN power chip | Public, but it has no license | Equations in Python | Planned in its specification, but no rule files found | No | No | Python |
| `ma2021igzo` | Oxide thin-film transistors | Yes | Not found in the files | The README mentions them, but we did not find them in the files | Not found in the files | Not found in the files | Commercial |
| [OpenPDK](https://arxiv.org/abs/2612.38515) | Silicon CMOS, 180 nm to 28 nm | Yes | Yes | Yes | Not stated | Not stated | Commercial |

## Notes on the closest work

- **MIT framework.** This is the closest technical work. It uses the technology of our two transistors, and the same model, MVSG. Its simulated voltage swings are within 0.1 V of the measurement, and its ring oscillator delay is about 10 % off, up to 500 °C. The authors fitted the model to their own transistors. For the flip-flop, the simulated setup time is much too short, and they say that accurate parasitic extraction is needed. We must cite this paper first, and we must not suggest that our circuit results are better.
- **The kit behind the MIT circuits.** In `yuan2022thesis`, the author thanks a colleague for help to "create our own process design kit". We found no public release of it. The same thesis says that a complete PDK with DRC, LVS, and parasitic extraction "is needed". A paper can cite that sentence as the reason for FreeGAN.
- **What we add to the MIT framework.** Our models use only published curves, all files are for open tools, and the rules and predictions of our [test](../validation/README.md) were saved before the comparison. We also extract the wires, and we give corners.
- **GaN-PDK.** This repository calculates properties of a GaN chip from physical equations. It has no layout and no checks. It uses the name "GaN PDK" in public, so our claim must say what our kit contains.
- **OpenPDK.** This work makes synthetic PDKs so that people can publish circuits. The idea is close to ours, but it covers only silicon and needs commercial tools.
- **Intel.** A 2026 paper, `bader2026digital`, shows circuits with thousands of gates, made from standard cells, in a GaN and silicon process. A reader will compare our small cell library and our 8-bit adder with it.

## Power circuits

We searched for power kits on 2026-12-28, after FreeGAN got its 100 V transistor, gate driver, and boost converter.

- **Published GaN power circuits use closed kits.** The papers that we checked use a kit from imec ([comparators](https://hal.science/hal-04186145v1), [gate drivers](https://hal.science/hal-05384938v1)) or from [Fraunhofer IAF](https://doi.org/10.1109/OJPEL.2023.3290190). The last one is an open-access design guide for GaN gate drivers. We found no netlists, models, or layouts with it.
- **A closed kit is not always hard to get.** EUROPRACTICE offers the imec kit to those who sign its license agreement. With FreeGAN, a student could start without a signature, and could change and share every file.
- **GaN-PDK is about power.** Its target is a GaN and CMOS chip for power delivery in data centers. Its specification plans DRC and LVS files. Our search of the code found no layout and no rule files. It can change, so check it again before a submission.
- **Vendor models are not a kit.** A vendor's SPICE model describes one finished part. It has no layout, no width to choose, and no design rules. EPC lets anyone download its models, and we found no license on the download page. Model terms that we read from two other vendors, both for silicon carbide parts, are strict. [Wolfspeed](https://go.wolfspeed.com/all-models) forbids distribution outside the user's organization, and [Infineon](https://forum.qorvo.com/uploads/short-url/8kuZLcuYVVZMWkk1a0kiazbCoQo.txt) asks users to keep the model confidential. Do not copy a vendor model into FreeGAN.
- **Silicon carbide.** We found PDKs for silicon carbide chips, but no openly licensed one. This search was short, so do not claim anything about silicon carbide.

## Teaching material

We found no openly licensed course or lab that teaches GaN chip design with an open kit. This search was shorter than the search for kits, so a paper must say "we found no", and not "the first".

| Material | Level | Open license |
|---|---|---|
| [ECEN 5014, University of Colorado Boulder](https://www.colorado.edu/faculty/popovic-zoya/sites/default/files/2024-08/ECEN5014-S2024-Syllabus.pdf) | Microwave chips, up to a tape-out, with a kit from WIN Semiconductors and commercial tools | None stated |
| [GaN Technology and Design, KU Leuven](https://onderwijsaanbod.kuleuven.be/opleidingen/e/CQ_58108753.htm) | GaN chips, for power and RF | None stated. Not offered in 2026-2027. |
| [imec tutorial](https://www.imec-int.com/en/innovation/build-your-gan-ics-with-imec-s-gan-on-soi-mpw-process/tutorial-gan-ics-in-gan-on-soi-technology) | A talk of 20 minutes on GaN power chips | None stated. It needs a form. |
| [CktGenius course](https://jimrod-norman-s-site-7963.thinkific.com/products/courses/cktgenius-ganpmicgatedriver-course) | Driver chips for GaN transistors | None stated. It costs 119 dollars. |
| [ECE 482/582, University of Tennessee](https://web.eecs.utk.edu/courses/spring2026/ece582/experiments.php) | Circuit boards | None stated |
| [EE561 gate drive design](https://github.com/mamirkhani823/EE561---Gate-Drive-Design) | Gate drive circuits and boards | No license |
| [watt-forge](https://github.com/Normansrule/watt-forge) | Lessons on converters, with a GaN design | MIT |

The gap is at the chip level: open lessons exist for GaN converters, and at least one chip course exists with a foundry's kit.

## What a journal paper needs

A new open kit is a contribution, but the first claim alone is thin for a journal. Earlier papers about PDKs also show that the kit works. `ma2021igzo` has a standard cell library and a 32-bit adder. ASAP7 has cell libraries.

FreeGAN has no wafer, so it needs another kind of evidence. This question would make the paper stronger:

> How well can a PDK from public data predict circuits that it did not use?

These steps answer it:

1. Predict published circuits that the fit did not use. The first round is [done](../validation/README.md): inverters of another process, and an inverter and ring oscillators of the MIT process.
2. Give the error, and the part of it that comes from each assumed value. The test gives this for the wires and the fringing capacitance.
3. Show the effect of corners and wiring on the result. This is also done for the first round.
4. Add a few logic cells and one larger circuit.

## Limits of the search

- **Sources:** OpenAlex, Crossref, Zenodo, GitHub, GitLab, and general web search. We also followed the papers that cite `xie2023dtco`, `yuan2022ring`, `bader2024designkit`, and `ma2021igzo`.
- **Added for power:** foundry and shuttle programs, university theses, vendor model pages, course pages, and one search in Chinese.
- **Not searched:** Google Scholar, patents, and work in other languages.
- **Read in full:** `xie2023dtco`, `yuan2022ring`, and the related parts of `yuan2022thesis`.
- **Abstract only:** the other IEEE papers and OpenPDK. Someone with library access must read `bader2024designkit` and `li2019ganonsoi` in full before we submit a paper.
- **Summaries:** we read most of the web pages in the two new sections through a tool that summarizes them. Read each page again before a paper quotes it.
- **EE561 and GaN-PDK:** we read parts of their files through GitHub's code search, not the whole repositories.
- **Terms not read:** the header of the EPC model files, and the terms for GaN models from Infineon, Navitas, and Nexperia.
- **GitHub:** the logic search covers names, descriptions, and README files. The power search also looked for GaN layer and rule files for KLayout, and found only FreeGAN and a layer list without a kit. GitHub's code search does not cover every repository.
- **Time:** repeat the search in the week before a submission. OpenPDK and `mahim2026rules` are both from the last months of 2026.

Search terms: "GaN PDK", "gallium nitride PDK", "GaN process design kit", "GaN design kit logic", "HEMT design kit", "GaN standard cell library", "GaN parasitic extraction", "GaN process variation logic", "open-source process design kit", "predictive process design kit", "MVSG", "GaN HEMT ngspice", and "GaN HEMT KLayout".

Search terms added for power: "GaN power design kit", "GaN power IC PDK", "GaN gate driver", "GaN half-bridge", "GaN boost converter", "eGaN", "p-GaN", "EPC2036", "wide bandgap PDK", "silicon carbide PDK", "predictive PDK" and "educational PDK" with GaN, "GaN MPW", and "GaN IC design course".
