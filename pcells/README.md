# Pcells

`freegan_pcells.py` holds the parameterized layouts of the two logic HEMTs, `hemt_e` and `hemt_d`. Phase 4 adds the other devices.

Open the library in the KLayout window:

```bash
klayout -e -l tech/freegan.lyp -rm pcells/freegan_pcells.py
```

Then use Edit > Instance, and choose the library `FreeGaN`.

| Parameter | Meaning | Range |
|---|---|---|
| `wf` | Width of one finger | 2 µm to 200 µm |
| `nf` | Number of fingers | 1 to 50 |
| `l` | Gate length | 0.5 µm to 10 µm |
| `lgs` | Gate-to-source spacing | 1 µm to 5 µm |
| `lgd` | Gate-to-drain spacing | 1.5 µm to 10 µm |
| `wbar` | Width of the metal bars for the source and the drain | 0.5 µm to 20 µm |

The Pcell rounds each size to the 0.05 µm grid and moves it into its range. The lower limits are design rules. The upper limits are a choice, not a physical limit.

## The range of the models

The models are fitted to `l` = `lgs` = `lgd` = 2 µm. The Pcell allows other sizes, because a layout can be legal without a valid model. For such a size, the name of the Pcell shows `MODEL NOT FITTED`, and the DRC deck gives a `FIT` warning.
