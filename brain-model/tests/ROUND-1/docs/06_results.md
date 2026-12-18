# Results: all three experiments, nulls included

Pre-registration: `docs/04_preregistration.md`, SHA-256 `53a14baf…`, committed before analysis (git commit `7d33e32`). Deviations: `docs/05_deviations.md`. Raw numbers: `results/*.json`. Compute: CPU only, 4 cores, **$0 GPU spend**.

## The 7 pre-registered tests (Holm-corrected)

| Test | Task | UBM-small AUC | Best scrambled copy (PERM) | Handcrafted (HAND) | UBM − PERM [95% CI] | p Holm | Verdict |
|---|---|---|---|---|---|---|---|
| P1 | Ivy: day vs night | 0.774 | 0.754 | 0.764 | +0.020 [+0.008, +0.032] | 0.005 | ✅ beats PERM; ≈ HAND (p = 0.06) |
| P2 | **Ivy: rain vs dry** | **0.948** | 0.797 | 0.919 | **+0.151 [+0.119, +0.180]** | < 0.001 | ✅ beats PERM **and** HAND |
| P3 | **Ivy: humid vs dry air** | **0.834** | 0.760 | 0.770 | **+0.074 [+0.054, +0.094]** | < 0.001 | ✅ beats PERM **and** HAND |
| P4 | Ivy: warm vs cool | 0.632 | 0.638 | 0.648 | −0.005 [−0.027, +0.016] | 1.00 | ❌ null |
| P5 | 18 plant genera: before vs after a stimulus | 0.745 | 0.741 | 0.684 | +0.004 [−0.041, +0.056] | 1.00 | ❌ null vs PERM (beats HAND) |
| P6 | Volcano: LP / VT / noise, train one campaign → test the other | 0.918 | 0.888 | 0.917 | +0.030 [+0.006, +0.055] | 0.034 | ✅ beats PERM; = HAND |
| P7 | Neonatal seizure detector → volcano events, zero-shot | 0.768 | **0.887** | 0.751 | −0.119 [−0.144, −0.098] | 1.00 | ❌ **null, reversed** |

Every UBM probe in the table beats its shuffled-label null (p = 0.005, the floor with 200 shuffles; p = 0.0005 with 2,000 for P7). All per-plant results for P1–P3 go the same way on 4 of 4 held-out plants.

## Verdicts against the pre-registered criteria

**Exp 1: plants (H11). DISCOVERY.**
- 3 of 5 tests are significant after Holm (P1, P2, P3).
- All beat the shuffled null.
- All hold on 4/4 held-out plants.
- It is a *strong* discovery for **rain** and **humidity**, where the model also beats handcrafted features.
- Day/night beats only the scrambled copy, and it does not survive the exploratory month holdout below. I treat it as **not robust**.
- Temperature and the 18-genera stimulus task are clean **nulls**.

**Exp 2: volcano (H16). DISCOVERY, weak form.**
- Pretrained beats scrambled (Holm p = 0.034) and beats the shuffled null in both directions (p = 0.005).
- Handcrafted features do just as well: mean over the two directions 0.965 vs UBM 0.953, and pooled 0.917 vs 0.918, p = 0.47.
- Conclusion: human-brain pretraining carries *some* useful structure to seismograms, but nothing a seismologist's spectral features don't already give.
- The exploratory 4× time-compression variant was **not run**: compute was spent recovering from container restarts.

**Exp 3: is a volcano having a seizure? (H17). NULL.**
- Sanity check S1 passed. The seizure probe works on 6 held-out newborns: AUC 0.83, range 0.76–0.96 per baby.
- Zero-shot on volcanoes, it does rank real events over noise (AUC 0.768, label-permutation p = 0.0005).
- But identically built **scrambled** networks trained on the same newborn data do *better* (0.875–0.887). So whatever "seizure-ness" the detector sees in volcanoes is not knowledge learned from human brains.
- The pre-registered directional secondary held: long-period (resonant) events score as more seizure-like than volcano-tectonic (fracture) events (AUC 0.905; mean P(seizure) 0.95 vs 0.69). This is equally true for the scrambled networks (0.85–0.87), so it says more about any rhythmic-transient detector than about brains.
- The handcrafted probe saturates (P ≈ 1 for all volcano windows): out of range, degenerate.

## Exploratory, post hoc (NOT pre-registered): confound checks on the plant result

Written and run after the pre-registered results were known. Script: `code/exp1_exploratory.py`. Output: `results/exp1_exploratory.json`.

The worry is that all four ivy plants share one weather station. Holding out a plant still tests on the same rainy days seen in training.

| Check | UBM | PERM (best) | HAND | UBM > PERM | UBM > HAND |
|---|---|---|---|---|---|
| Rain, train on other plants **and other months**, test on new plant + new month | 0.940 | 0.788 | 0.912 | +0.152, p < 0.001 | +0.028, p < 0.001 |
| Rain vs dry, **humid air only** (RH ≥ 85 %) | 0.950 | 0.812 | 0.916 | +0.137, p < 0.001 | +0.033, p < 0.001 |
| Rain vs dry, **night only** | 0.943 | 0.811 | 0.909 | +0.133, p < 0.001 | +0.035, p < 0.001 |
| Humidity, new plant + new month | 0.795 | 0.757 | 0.724 | +0.038, p < 0.001 | +0.071, p < 0.001 |
| Humidity, **no rain within ±2 h** | 0.826 | 0.802 | 0.792 | +0.024, p < 0.001 | +0.033, p < 0.001 |
| Day/night, new plant + new month | 0.735 | 0.735 | 0.748 | +0.000, p = 0.50 | −0.013 |
| Temperature, new plant + new month | 0.588 | 0.619 | 0.606 | −0.031 | −0.018 |

Rain and humidity survive every check. Day/night collapses to the scrambled level once months are held out, so the P1 "hit" was most likely seasonal drift, and I'm downgrading it. The smaller UBM-tiny model replicates rain (0.936) and humidity (0.821).

**Sample size, stated plainly.** 852 rainy windows come from **45 distinct rain days** at one site (Germany, July–November 2024), 4 ivy plants, one sensor type (PhytoNode).
