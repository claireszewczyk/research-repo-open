# Results: W6 music-listening matching

**Headline: NULL.**
- **T1:** 20 people each heard 12 songs. Given 8 s of EEG from a new person, no method could say which song was playing better than chance. That covers frozen UBM (small and base, every readout, per-subject z-scored or not), its scrambled-weight twin, handcrafted features and an envelope-tracking (backward TRF) decoder. Every T1 pipeline sat between 0.059 and 0.101 balanced accuracy, with chance at 0.083 and the shuffled-label null's 95th percentile at about 0.10.
- **T2:** zero-shot moment retrieval from held-out songs was also at chance for every arm (rank accuracy 0.49-0.52, chance 0.50).
- None of the 9 pre-registered primary tests passed, raw or after Holm.
- The pre-registered kill tests found no artifact to explain away, because there was no effect to explain.

All numbers are in `results/` (summary.md / summary.json, plus one JSON per sweep, null, kill test and the second dataset).

## Pre-flight

- MUSIN-G (ds003774, CC0): all 240 song files are present.
  - For every file, file length − WAV duration is 10.03-10.06 s, which is consistent with the song starting at 10.0 s.
  - In sub-001 the files are exact crops of the continuous recording (r ≈ 1.00), starting exactly 10.0 s before the stimulus marker.
- **Dataset trap (new):** for the other 19 participants, `sourcedata/` does not match that participant's session files (r ≈ 0.1; the sampling-rate pattern differs too: source 1000 Hz for participants 6-10 and 12-17, session files 1000 Hz for 2, 4-9 and 17-20). I did not cross-match between participant ids (person-matching rule). Use the session files and treat `sourcedata/` as unlinked.
- Onset-ERP check: post-onset amplitude about 1.8× baseline, but the sign wasn't consistent across participants, so it doesn't independently confirm alignment (results/preflight_onset_erp.txt).
- Pretraining contamination: MUSIN-G isn't in UBM's release corpus list. ds002721 probably is (`Daly2020Neural`, self-supervised, no labels).

## T1: song identification (12-way, held-out participants, per-participant balanced accuracy, chance 0.083)

Best pipelines by mean of the two halves (full table of 33 pipelines in results/summary.md):

| pipeline | half A | half B |
|---|---|---|
| ubmz_base_mean:gbm | 0.091 | 0.100 |
| ubmz_base_mean:lr | 0.090 | 0.097 |
| handz:gbm | 0.098 | 0.089 |
| perm_ubmz_base_mean:gbm | 0.085 | 0.097 |
| perm_ubmz_base_mean:lr | 0.091 | 0.089 |
| trf:lr (envelope-tracking decoder, no classifier) | 0.084 | 0.087 |
| hand:lr | 0.079 | 0.070 |
| ubm_base_mean:lr | 0.073 | 0.089 |

Selection and confirmation:

| direction | selected UBM | selected HAND | UBM | HAND | PERM | Δ UBM−HAND | null mean / 95th | P1 (Δ > 0.02) | P2 (UBM > PERM) | P3 (> null) |
|---|---|---|---|---|---|---|---|---|---|---|
| A→B | ubmz_base_mean:gbm | handz:gbm | 0.100 | 0.089 | 0.097 | +0.011 | 0.082 / 0.102 | 0.787 | 0.369 | 0.080 |
| B→A | ubmz_base_mean:gbm | hand:gbm | 0.091 | 0.074 | 0.085 | +0.016 | 0.082 / 0.100 | 0.633 | 0.236 | 0.234 |

- The same UBM arm was selected in both directions: per-subject z-scored base embeddings with GBM. Its edge over HAND (+0.011, +0.016) is below the margin, not significant, and the selected HAND arms are themselves at chance.
- Descriptive 20-participant CV: UBMz-base GBM 0.084, PERM 0.082, HANDz GBM 0.093, HAND GBM 0.085.

## T2: moment retrieval (zero-shot across songs and participants; rank accuracy, chance 0.50 / top-1, chance 0.02)

| arm | AST (primary) | MEL | ONSET |
|---|---|---|---|
| UBM-base-h1 | 0.503 / 0.025 | 0.505 / 0.031 | 0.496 / 0.019 |
| PERM-base-h1 | 0.494 / 0.024 | 0.519 / 0.034 | 0.500 / 0.021 |
| HAND-T2 | 0.506 / 0.024 | 0.520 / 0.028 | 0.504 / 0.021 |
| HANDz-T2 | 0.505 / 0.025 | 0.524 / 0.033 | 0.505 / 0.019 |
| UBM + HANDz | 0.500 / 0.025 | 0.523 / 0.030 | 0.501 / 0.019 |

- Primary contrast: UBM − HANDz = −0.002 (P4 = 0.999).
- UBM − PERM = +0.009 (P5 = 0.023 raw, 0.19 Holm).
- UBM vs the circular-shift null (mean 0.493, 95th 0.501): P6 = 0.015 raw, 0.13 Holm.

## Holm over the 9 primary p-values

Nothing passes. The smallest Holm-adjusted p is 0.134 (P6).

## Kill tests (all run; none needed, since nothing passed)

| test | A→B | B→A | threshold / reading |
|---|---|---|---|
| K1 PERM gap (UBM − PERM) | +0.004 | +0.006 | ≤ 0.01: no UBM claim possible |
| K2 loudness-only brain arm | 0.084 | 0.081 | at chance (UBM wasn't above it by much either) |
| K3a EMG / high-band arm | 0.088 | 0.073 | at chance: no song-locked muscle signal across people |
| K3b drop 14 fronto-temporal channels: UBM / HAND / Δ | 0.098 / 0.105 / −0.007 | 0.092 / 0.072 / +0.019 | Δ moves within noise |
| K4 drift-proxy file classifier (time-in-session) | 0.050 (all 20) | | at chance: no exploitable order/drift structure |
| K4 UBM with drift regressed out | 0.080 | 0.090 | — |
| K5 min jackknife Δ / top-2 share of gain | +0.003 / 0.61 | +0.011 / 0.51 | the small Δ leans on 2 participants in A→B |
| K6 file-level statistics classifier | 0.058 (all 20) | | at chance: per-file gain/variance carries no song label |
| K6 UBM with per-file z | 0.085 | 0.084 | — |
| Sensitivity: drop the onset window (k = 0), UBM / HAND | 0.101 / 0.090 | 0.090 / 0.074 | unchanged |
| Audio-only loudness/tempo classifier (stimulus side) | 0.706 (all 20) | | the songs are trivially separable acoustically; the EEG just doesn't carry that across people |

## Second dataset: ds002721 (exploratory, contamination-flagged; 6 clips, chance 0.167; 26 participants, 396 windows; pooled balanced accuracy)

| arm | LR | GBM |
|---|---|---|
| HAND | 0.205 | 0.247 |
| HANDz | **0.279** | 0.226 |
| UBM-base mean | 0.218 | 0.141 |
| UBMz-base mean | 0.225 | 0.215 |
| PERM-base mean | 0.194 | 0.158 |

- The best UBM arm (UBMz LR, 0.225) beats a 100-rep null (mean 0.163, p = 0.0099), but HANDz LR (0.279) beats UBM.
- So the second dataset doesn't support a UBM advantage either.
- Its above-chance level is itself suspicious (see the danger list): clip position within runs wasn't checked, and most participants heard only 1-3 of these clips, so the within-participant label permutation is weak.

## Weird things, ranked by danger (could be silently wrong first)

1. **Onset alignment for 19/20 participants is inferred, not verified.** If the session files weren't exactly 10.0 s pre-onset crops, everything stimulus-locked (ENV/TRF decoder, all of T2) would be degraded towards chance, and this could be part of why T2 is null. Evidence for alignment: sub-001 is exact, and all 240 files have the same 10.03-10.06 s excess length. Evidence against: none, but the onset ERP didn't confirm it. T1 (classifiers with no time-locking) doesn't depend on it.
2. **The T2 null isn't centred on 0.5** (mean 0.493, SD 0.004), and PERM (0.494) sits on it. The rank metric is biased slightly downward under this pipeline, so comparing T2 numbers to 0.5 instead of the null overstates or understates things by about 0.007. UBM and HANDz are both about 0.01 above the null; neither beats the other.
3. **ds002721 decodes above chance with handcrafted features (0.28 vs 0.167)** while MUSIN-G is at chance. That could be a real dataset difference (19-ch 10-20, shorter clips), or a clip-position/run confound I didn't test, plus possible UBM pretraining overlap. Don't cite it without a position control.
4. **MEL-target retrieval is slightly above the null for HAND and PERM (0.52)** but not for UBM (0.505). That's small and exploratory, possibly coarse loudness tracking; it doesn't favour UBM.
5. **Winner's curse in arm selection:** the selected pipelines (about 0.09-0.10) are the maxima of 14-19 near-chance candidates, so even these small numbers are optimistic.

## Predictions vs outcome

- I predicted HAND-best 0.13, UBM-best 0.13 and Δ ≈ 0. The outcome was 0.074-0.089, 0.091-0.100 and Δ +0.01, all at chance.
- I predicted T2 at 0.53 for AST. The outcome was 0.50.
- I predicted a NULL verdict, and it was NULL. Cross-participant decoding was even harder than I guessed.
