# W4 UBMz sleep confirmation: pre-registration

Date: 2026-12-17, written 06:30–06:40 UTC. **No analysis has been run on real features.** Before writing this I opened only: S3 listings, `dataset_description.json`, `participants.tsv`, `README`s, one events.tsv per dataset, one Surrey scoring profile and the Surrey conversion code (to decode the stage codes), and EDF headers. Real EEG was touched three ways, none of which looks at features against labels. (a) A speed benchmark on 128 windows of ds007181 sub-02. (b) Two smoke builds (ds007181 sub-02, ds005207 sub-001), where I checked only array shapes, epoch onsets and stage counts. (c) The full feature build, started at about 06:29 UTC before this file was hashed (deviation D0). Every analysis step was checked only on synthetic data (`analyze.py --dry`). The SHA-256 of this file and of the code is in `docs/00_hashes.txt`. Any later change goes in `docs/deviations.md`, timestamped, before the affected result is seen.

## 1. Question

Does per-night z-scoring of frozen UBM-base embeddings (UBMz) add to level-free handcrafted features (HANDz) for 5-stage adult sleep staging, on data it was not found on, holding out subjects within each lab? And does that survive when the z-score statistics cannot know the night's stage mix?

## 2. Data (OpenNeuro, CC0, from s3.amazonaws.com/openneuro.org only)

| | ds007181 (Chongqing PSG) | ds005207 (Surrey PSG) |
|---|---|---|
| nights | 59 (32 healthy, 27 zoster-associated neuralgia; group never used) | 19 (healthy; sub-007 has no PSG EDF) |
| labels | `stage` W/N1/N2/N3/REM, majority vote of 3 AASM scorers | `Sleep profile_psg.txt` (Wake/N1/N2/N3(N4→N3)/REM), aligned by timestamp to the EDF start (the profile starts ~19 s before the EDF) |
| channels | F3-M2 F4-M1 C3-M2 C4-M1 O1-M2 O2-M1 (1024 Hz → 256 Hz anti-aliased for memory) | F3:A2 F4:A1 C3:A2 C4:A1 O1:A2 O2:A1 (128 Hz in a 256 Hz EDF) |
| EOG/EMG (kill test only) | E1-M2, E2-M2, Chin 1-Chin 2 | EOG1:A2, EOG2:A1, EMG1:EMG3 |

Not ds005555. Each dataset is analysed separately, never pooled. Labels other than the 5 stages (A, artefact, movement, unscored) are never scored windows.

## 3. Windows and readout (W4 / CHECK home-turf, unchanged)

- **Scored windows:** ≤ 40 epochs per stage per night, rng = crc32("ds/unit"), the W4 rule.
- **UBM:** `universal_brain.load_processor(size, device="eeg")` once per night (whole recording), then two 8-s windows at onset+7 s and onset+15 s, embeddings token-mean and the two windows averaged. Encoders: UBM-small (384-d), UBM-base (768-d), PERM-base (every parameter tensor's entries permuted, torch.Generator seed 7).
- **HAND:** the CHECK home-turf/W4 feature set on onset+7 to +23 s (158 features on 6 channels). **EXG:** the HAND per-channel block on 2 EOG + 1 EMG (69 features).
- **z-score:** for each night and block, subtract the mean and divide by the per-dimension SD (floor 1e-6), using statistics from one of three **z-sources**. The same source is used for every z-scored block in an arm.
  - `eval` (**primary; exact W4 replication**): the night's scored windows (the ≤40-per-stage sample, which is chosen with the labels).
  - `hour` (**leak kill K3**): every 30-s epoch starting in the first 3600 s of the scored record. Label-free, and blind to the rest of the night.
  - `night` (secondary): 100 epochs evenly spaced over the whole scored record. Label-free, but it sees the natural stage mix.

## 4. Arms

Alone: HAND, HANDz, UBM-b, UBMz-b, PERM-b, PERMz-b, UBM-s, UBMz-s, EXGz.
With HANDz: HAND+HANDz, UBM-b+HANDz, **UBMz-b+HANDz** (primary arm), PERM-b+HANDz, PERMz-b+HANDz, UBM-s+HANDz, UBMz-s+HANDz, HANDz+EXGz, UBMz-b+HANDz+EXGz.
Every arm with a z-block is run under all three z-sources; raw-only arms are run once.

## 5. Probe and validation (fixed in advance)

`StandardScaler` fitted on the training windows, then `LogisticRegression(C=0.1, class_weight="balanced", lbfgs, max_iter=3000)`. This is the W4 probe; no tuning. A class missing from the training data gets probability 0.
**5-fold subject-held-out CV within each dataset:** folds = `default_rng(2026).permutation(n_nights)[f::5]`. Every scored window is predicted by a model that never saw its night.
- **N = all:** train on the other 4 folds.
- **N = 4 (few labels):** per fold, 20 draws of 4 training nights (`default_rng([2026, fold])`), each scored on the held-out fold. Draw d is assembled across folds; s(4) = mean over draws.

**Metric:** Cohen's kappa from the pooled confusion matrix over all held-out windows of the dataset (W4 rule). Also reported: balanced accuracy and per-stage F1.
**Uncertainty:** night-level bootstrap, B = 2000 (multinomial weights over nights, rng 7; at N = 4, the 20 draws are also resampled), paired across arms. 95% percentile CI; one-sided p = (1 + #{Δ* ≤ 0}) / (B + 1).

## 6. Hypotheses and tests

**Primary family (Holm over 2, α = 0.05; both must pass):**
- P1: ds007181, Δκ(UBMz-b+HANDz − HANDz), z-source eval, N = all, > 0.
- P2: ds005207, the same.

**Shuffled-label null on the primary:** 200 reps per dataset. Labels are permuted within each training night (keeping its stage mix), and HANDz and UBMz-b+HANDz are refit, N = all. p_null = (1 + #{null Δ ≥ observed}) / 201. Needs p_null < 0.05 in both datasets.

**Secondary family (Holm over 6 = 3 tests × 2 datasets):**
- S1 (does z-scoring help?): UBMz-b+HANDz − UBM-b+HANDz.
- S2 (is it the learned weights?): UBMz-b+HANDz − PERMz-b+HANDz.
- S4 (few labels): the primary contrast at N = 4.

**Descriptive (no Holm):**
- Per-stage F1 differences, especially N1 and REM.
- UBMz-b − UBM-b alone.
- UBM-small analogues.
- The whole-night (`night`) z-source.
- HANDz under each z-source.
- EXGz alone.
- Bonus cross-lab (§9).

## 7. Kill tests (computed in both datasets; a kill fires if it fires in either)

- **K1 PERMz:** Δκ(PERMz-b+HANDz − HANDz) ≥ 50% of the primary Δ, or S2 unadjusted p ≥ 0.05.
- **K2 one or two nights:** drop the 2 nights with the largest per-night Δκ (each night's own kappa, primary arms) and recompute the pooled Δ with the night bootstrap. It fires if the 95% CI lower bound is ≤ 0. Also reported: the share of nights with Δ > 0 and the median per-night Δ.
- **K3 stage-mix leak (first hour):** Δκ(UBMz-b+HANDz[hour] − HANDz[hour]), N = all. It fires if the CI lower bound is ≤ 0, or if the point estimate is < 50% of the primary Δ in that dataset. **If K3 fires, the verdict is KILLED** (the user's rule: if the first-hour version loses the gain, call it KILLED).
- **K4 EOG/EMG:** Δκ(UBMz-b+HANDz+EXGz − HANDz+EXGz), z-source eval. It fires if the CI lower bound is ≤ 0 or the point estimate is < 50% of the primary Δ, meaning UBMz's gain is absorbed by eye and muscle features.

## 8. Verdict rules

- **BLOCKED:** data or compute prevents the primary in either dataset.
- **NULL:** P1 or P2 fails Holm, or either shuffled null has p ≥ 0.05, or the primary Δ is < +0.010 in either dataset.
- **KILLED:** the primary passes but any of K1–K4 fires.
- **STRONG:** the primary passes, no kill fires, Δ ≥ +0.020 in both datasets, S1 has a CI above 0 in both, and S4 has a CI above 0 in both.
- **WEAK:** the primary passes, no kill fires, STRONG not met.

## 9. Bonus (descriptive, if time allows)

- **Cross-lab:** train on all nights of one dataset and test on all of the other, both directions. Arms: HANDz, UBM-b+HANDz, UBMz-b+HANDz, PERMz-b+HANDz (eval), HANDz[hour], UBMz-b+HANDz[hour], UBM-b, UBMz-b, UBMz-b[hour]. Kappa with a CI from a night bootstrap of the test set.
- **Lab identification:** logistic regression (same probe) predicting the dataset from HAND, HANDz, UBM-b, UBMz-b, UBMz-b[hour], PERM-b, PERMz-b. 5-fold CV grouped by night over both datasets; AUC. This measures how much lab fingerprint each representation carries.

## 10. Power

Assumptions (from W4 BOAS and scorecard CIs): per-night SD of the paired kappa difference ≈ 0.05. Pooled-kappa SE ≈ 0.05/√n gives ≈ 0.0065 (ds007181, n = 59) and ≈ 0.0115 (ds005207, n = 19). With Holm's worst case, one-sided α = 0.025 (z = 1.96), and 80% power (z = 0.84), the minimum detectable Δ ≈ 0.018 (ds007181) and ≈ 0.032 (ds005207). A true +0.02 has about 85% power in ds007181 but only about 40% in Surrey, so **Surrey is the weak link**. A Surrey failure with a positive point estimate would be NULL for lack of power, not evidence against UBMz. The 200-rep null resolves p down to 0.005.

## 11. Predicted numbers (written before running)

| | ds007181 | ds005207 |
|---|---|---|
| HANDz κ (eval, N=all) | 0.70 | 0.68 |
| UBMz-b+HANDz κ | 0.725 | 0.705 |
| **primary Δ** | **+0.025** | **+0.025** |
| Δ at N = 4 | +0.03 | +0.03 |
| S1 UBMz vs UBM (+HANDz) | +0.015 | +0.015 |
| PERMz-b+HANDz − HANDz | −0.02 | −0.02 |
| K3 first-hour Δ | +0.005 | +0.00 |
| N1 / REM F1 change | +0.03 / +0.03 | +0.03 / +0.03 |

My main expectation: the eval-source gain replicates in ds007181 and is borderline in Surrey, and the first-hour version loses most of it. Predicted verdict: KILLED 40% (mostly K3), NULL 30% (mostly Surrey power), WEAK 22%, STRONG 8%.

## 12. Housekeeping

- One fresh process per night; atomic writes; resumable; embeddings cached once. Raw downloads are deleted after each night.
- A night that fails to build twice is dropped before analysis and logged. If ds007181 ends with fewer than 30 nights, or Surrey with fewer than 15, the affected primary is BLOCKED.
- Public, consented, de-identified CC0 data. No re-identification, no diagnosis claims (the patient group is never used). UBM weights CC BY-NC 4.0, so this is non-commercial research. CPU only.
