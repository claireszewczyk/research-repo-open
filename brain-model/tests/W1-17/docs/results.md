# Results: idea #17, finger-pulse PPG read as EEG, predicting breathing rate

**Headline: NULL.** Frozen UBM embeddings of finger PPG carry no usable breathing-rate information. On 198 held-out people, UBM's error (2.51 breaths/min) matches predicting everyone's average (2.49) and is worse than all 200 shuffled-label refits. Its within-person tracking is r = −0.04. Scrambled weights do the same. The handcrafted PPG-respiration features (HAND) get 1.57 breaths/min and r = 0.50, and keep most of that on the second dataset with no retuning. The same frozen UBM embeddings do track **heart rate** (within-person r = 0.79), so the model sees the pulse but not the breathing.

Everything below follows `docs/preregistration.md` (SHA-256 `ff3c6eaf…`, git commit 2b12b7f at 02:16 UTC, before any download) and `docs/deviations.md`. Numbers come from `results/primary.json`, `results/kills.json`, `results/null.json`, `results/qc.json` and, for the exploratory checks, `results/exploratory_sanity.json`.

## Data actually used

| | D1, primary | D2, second |
|---|---|---|
| Dataset | AOMIC-PIOP1, ds002785 (Amsterdam, Philips) | ds003592 (Spreng ageing set, Ithaca site) |
| PPG and reference | finger pulse ox + respiration belt, 496 Hz, resampled to 40 Hz | pulse ox + respiration belt, 40 or 50 Hz, resampled to 40 Hz |
| People analysed | 198 of 198 files | 227 of 231 files (4 recordings were under 40 s long) |
| 32-s segments kept | 6,212 | 7,561 |
| Belt breathing rate | mean 16.6, SD 3.2 breaths/min | mean 15.4, SD 3.7 |
| Segments with strict reference agreement | 87% | 91% |

The datasets named in the brief (ds003838, ds006848) have PPG and ECG but no breathing channel, and both come from one lab. That swap was logged in the pre-registration before any download.

## Primary tests (Holm over 6)

| Test | Result | Difference (95% CI) | Holm p | Pass |
|---|---|---|---|---|
| P1 D1 MAE, UBM vs scrambled weights (best seed) | 2.507 vs 2.494 | −0.013 (−0.030 to 0.003) | 1.0 | no |
| P2 D1 MAE, UBM vs HAND | 2.507 vs 1.570 | −0.94 (−1.06 to −0.80) | 1.0 | no |
| P3 D2 transfer MAE, UBM vs HAND | 3.021 vs 2.296 | −0.73 (−0.91 to −0.54) | 1.0 | no |
| P4 D1 within-person r, UBM vs HAND | −0.04 vs 0.50 | Δz −0.59 (−0.66 to −0.53) | 1.0 | no |
| P5 D1 UBM vs 200 shuffled-label refits | 2.507 vs null mean 2.493, best null 2.486 | | 1.0 | no |
| P6 D2 transfer MAE, UBM vs scrambled weights | 3.021 vs 3.098 | +0.077 (0.050 to 0.103) | < 0.001 | yes, but see danger item 1 |

A positive difference favours UBM. **The verdict by the pre-registered rule is NULL**, because P1 and P5 fail.

## All methods

**D1, held-out people (10-fold, grouped by subject)**

| Method | MAE (breaths/min) | Within-person r | Pooled r | Predicted MAE / r |
|---|---|---|---|---|
| Predict the training mean | 2.49 | n/a | n/a | 2.8 |
| HR twin (HR, SDNN, RMSSD, amplitude) | 2.44 | 0.24 | 0.23 | 2.7 / 0.05 |
| Scrambled weights (best of 3 seeds) | 2.49 | −0.02 | −0.04 | 2.5 / 0.15 |
| **UBM** | **2.51** | **−0.04** | **−0.06** | 2.2 / 0.30 |
| Fusion estimator, no training | 4.29 | 0.23 | 0.32 | 2.0 / 0.50 |
| **HAND** | **1.57** | **0.50** | **0.72** | 1.6 / 0.55 |

**D2, frozen transfer from D1** (D2 within-dataset CV in brackets)

| Method | MAE | Within-person r | Pooled r |
|---|---|---|---|
| Predict D1's mean | 3.08 (2.97) | n/a | n/a |
| HR twin | 3.00 (2.97) | 0.18 (0.16) | 0.11 |
| Scrambled weights | 3.10 (2.85) | −0.02 (0.06) | −0.06 |
| **UBM** | **3.02 (2.88)** | **−0.03 (0.01)** | 0.23 |
| Fusion, no training | 4.73 | 0.12 | 0.23 |
| **HAND** | **2.30 (2.08)** | **0.28 (0.29)** | 0.55 |

I predicted HAND almost exactly (1.6 and 0.55 predicted, 1.57 and 0.50 observed). I overestimated UBM (predicted 2.2 and r = 0.30), and the textbook fusion estimator did far worse than I expected.

## Kill tests

| Test | What happened | Rule outcome |
|---|---|---|
| K1 HR twin | The HR-only probe beat UBM (2.44 vs 2.51, difference 0.07, CI 0.02 to 0.12), and UBM's within-person r is below 0.10 | **Flagged.** Nothing in UBM beyond what heart rate gives, and not even that |
| K2 Beats shuffled, frozen probes | HAND r 0.50 → 0.04. HR twin 0.24 → 0.04. Fusion 0.23 → 0.02. UBM −0.04 → −0.04 | The surrogate works as designed. It destroys every method that had breathing information. UBM had none to lose |
| K3 Beat timing only, retrained (bonus) | HAND keeps r = 0.48 (95% of real) and MAE 1.64. UBM r = 0.05, MAE 2.51. UBM vs scrambled weights on K3, p = 0.82 | UBM "still works": no, because it never worked. In this data almost all breathing information in the PPG sits in beat timing, which is respiratory sinus arrhythmia, the boring twin |
| K4 Real-time mapping (X1, four 8-s windows) | UBM 2.51, r = 0.02. Scrambled weights 2.50, r = −0.01. UBM vs scrambled weights, p = 0.81 | Same null at the other timescale. Timescale isn't the reason |
| K5 Strict reference subset (5,406 segments) | UBM 2.46 vs mean-only 2.44. HAND 1.48, r = 0.52 | No sign flips. A noisy reference isn't the reason |
| K6 D2 by site and age | All 227 analysed D2 people are from site 1 (Ithaca). Older adults: UBM 3.64 vs HAND 2.86. Younger: 2.67 vs 1.97 | The by-site check can't be done. HAND leads in both age groups |

## Exploratory checks (post hoc, not pre-registered, no multiple-comparison correction)

I ran these because a flat null can also mean a broken pipeline.

- **UBM sees the pulse.** The same frozen X4 embeddings predict heart rate in held-out people with within-person r = 0.79 (MAE 2.2 beats/min, against an SD of 11.5). Scrambled weights get r = 0.62. The input path works, and pretraining helps with heart rate. It just doesn't carry breathing rate.
- **The probe collapse isn't a grid artefact.** For UBM and scrambled weights, inner CV picked the largest ridge penalty (1e5) in every fold, which means "predict the mean". With the grid widened to 1e-4 to 1e7, it picks 1e6 to 1e7, with the same MAE (2.49) and r = −0.05.
- **No clipping.** On a real recording, 0% of preprocessed samples hit the ±20 clip, and the embeddings vary across windows.

## Weird findings, ranked by danger (results that could be silently wrong come first)

1. **The one "pass" is misleading.** P6 says UBM beats scrambled weights on D2 transfer, with Holm p < 0.001. But UBM's within-person r on D2 is −0.03, and it beats just predicting D1's mean by only 0.055 breaths/min. The pass comes from slightly better between-person calibration (pooled r 0.23) and contains no breath tracking. Anyone who reads the test table without the within-person column could report "UBM transfers better than scrambled weights". It doesn't, in any sense that matters here.
2. **The textbook no-training fusion estimator is much worse than guessing the mean** (4.29 vs 2.49 on D1). That could be a real property of 32-s scanner PPG at 40 Hz, where spectral peaks of short modulation series are unstable. It could also be a bug in my peak-picking for single estimates that the trained HAND probe papers over. I haven't checked which. It doesn't change the verdict, because the trained HAND beats UBM either way, but nobody should cite FUSION-0 as "the classic method" without checking `ppglib._mod_series_feats`.
3. **UBM's MAE is worse than all 200 shuffled-label refits.** That sounds alarming, but it's what a near-mean prediction with a little residual noise produces when there's no signal. The exploratory heart-rate check rules out a dead pipeline.
4. **UBM encodes heart rate better than scrambled weights** (r 0.79 vs 0.62). It's a single post-hoc comparison, so treat it as a lead only. It's also the trivial physiological variable.
5. **The boring twin carries nearly everything.** HAND keeps 95% of its tracking from beat timing alone. A model that wants breathing rate from PPG needs beat-to-beat timing to about 25 ms across roughly 30 beats. UBM's mean-pooled 8-s embedding plausibly averages that away. This is a likely mechanism for the null, though not a tested one.
6. **D2 is effectively one site.** None of the 227 analysed D2 people came from site 2 (Toronto), so the planned per-site check (K6) couldn't run. The transfer is still across labs, countries, scanners and ages.
7. **Both datasets are supine, at rest, in an MRI scanner.** That's a different setting from the wearable use case in the idea's "who benefits" column. A wrist or ambulatory test wasn't possible on reachable public data with a breathing reference.

## What's still open

- Token-level features (no mean-pooling over the 16 time patches) were not tried. That would be a new, separately pre-registered idea, not a rescue of this one.
- A clinical PPG set with manual breath annotations (BIDMC or CapnoBase) wasn't used, because their home host physionet.org is blocked here. See the README's by-hand list.
