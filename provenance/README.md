# Provenance

Every number in the kit must trace back to a public source. This directory holds the sources and the values that they report. Phase 0 makes the format. Phase 1 adds the first real data.

- `sources.bib` holds the cited documents.
- `entries/` holds the provenance entries. Use one YAML file per topic, for example `epi.yaml`.
- `schema.json` is the JSON Schema for the entries and for the files in `params/`. It also holds the list of allowed units.

Run the checker after each change:

```bash
python tools/check_provenance.py
```

## Sources

Each BibTeX entry needs a `doi` or an `isbn`. A source without either needs a `url` and a `note` that gives the reason. The checker reports that source as a warning.

Some entries in `sources.bib` have a note that starts with `NOTE:`. Part of their metadata is not verified. Check them against the publisher before you use them for a value:

| Key | Problem |
|---|---|
| `zhu2025open3dflow` | Volume and pages not verified |
| `open3dbench2025` | No author list; preprint |
| `khandelwal2022asmbook` | ISBN taken from the publisher URL |
| `meneghini2021ganpower` | Article number not verified |
| `li2019bufferleakage` | Author list and end page not verified |
| `liu2011hightemp` | Issue and end page not verified |
| `then2019iedm` | DOI inferred from the IEEE Xplore document number; author list and pages not verified |

## Provenance entries

An entry is one value as a source reports it, with the conditions.

```yaml
- id: epi.algan.thickness.chen2017   # unique, dot-separated, lowercase
  quantity: AlGaN barrier thickness
  value: 15
  unit: nm                           # from the list in schema.json
  uncertainty: null                  # number in the same unit, or null
  conditions: {}                     # for example {T: 300 K, VGS: 0 V}
  source: chen2017ganonsi            # key in sources.bib
  location: "Table II"               # figure, table, equation, or page
  method: reported                   # reported, digitized, derived, measured, or estimated
  derivation: null                   # text, if the method is derived or estimated
  added_by: example
  added_on: 2026-12-25
  notes: ""
```

Some methods have an extra rule:

| Method | Rule |
|---|---|
| `derived`, `estimated` | Write how you got the value in `derivation`. |
| `digitized` | Fill in `location`. Name the digitizer tool in `notes`. |
| `measured` | Use a `@misc` or `@dataset` source with a DOI, for example a Zenodo record. |

## Parameters

A parameter is a value that the kit uses. The files in `params/` hold them.

```yaml
- name: epi.algan.thickness
  value: 15
  unit: nm
  provenance: [epi.algan.thickness.chen2017]
  status: draft                      # draft, reviewed, or frozen
  notes: "Example only."
```

If the unit differs from the unit of a provenance entry, add a `conversion` field. Write in it how you converted the value.
