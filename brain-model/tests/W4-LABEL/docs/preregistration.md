# W4 label efficiency: pre-registration

Date: 2026-12-17. Written before any EEG signal was read or any feature computed. Only S3 listings, `participants.tsv`, one sleep `events.tsv` and the annotation counts of two MI files were opened (to confirm labels exist). Encoder speed was measured on synthetic noise only. SHA-256 of this file is in `docs/00_hashes.txt`. Any later change goes in `docs/deviations.md` with a timestamp, before the affected result is seen.

## 1. Question

When the probe is trained on only a few labelled people, do frozen UBM features add more on top of level-free handcrafted features (HANDz) than they do when many people are labelled? Tested within one dataset at a time, holding out people.

## 2. Data (all OpenNeuro, CC0, read from `s3.amazonaws.com/openneuro.org`)

| Task | Dataset | People | Fixed test set | Training pool ("all") | Windows (as CHECK home-turf) | Metric |
|---|---|---|---|---|---|---|
| Sleep staging, 5 class | ds005555 BOAS, acq-psg, human `stage_hum` (0–4); one night per distinct person (first night per `pid`), 56 people drawn with `random.seed(4)` | 56 | 20 | 36 | 30-s epochs, ≤ 40 per stage per person (seeded by crc32 of the person id); UBM: two 8-s windows at onset+7 s and +15 s, averaged; HAND on onset+7 to +23 s; F3 F4 C3 C4 O1 O2 | Cohen's kappa (argmax), pooled over test windows |
| Eyes open vs closed | ds004148 session 1, eyesopen and eyesclosed files | 60 | 20 | 40 | 8-s windows from 8 s, ≤ 20 per file; 19 10-20 channels | ROC AUC, pooled |
| Motor imagery left vs right fist | ds004362 (PhysioNet EEGMMIDB on OpenNeuro, not the HF mirror), runs 4, 8, 12, cues TASK2T1/TASK2T2; sub-088, 092, 100, 104 excluded as in home-turf | 105 | 35 | 70 | 4 s from cue; 21 central channels | ROC AUC, pooled |

The test set per task is drawn once with `numpy.random.default_rng(2026)` permutation of the sorted person list (first n_test persons are the test set). Test and pool are disjoint and asserted in code.

## 3. Features (arms)

All embeddings are token means over all channel × time tokens, computed with `universal_brain.load_encoder(size, device="eeg")` and `load_processor(size, device="eeg")`, one recording (file) per processor call, as in the scorecard.

| Arm | Content |
|---|---|
| HAND | CHECK home-turf HAND on µV (per-channel log and relative band powers δ θ α σ β γ, 1/f slope and offset, Hjorth, line length, spectral entropy, SEF90, peak alpha, skew, kurtosis, plus coherence). MI also gets the home-turf ERD block (α/β ERD vs the 2 s before the cue, and C3−C4 laterality). Level and log-power are included. |
| HANDz | HAND z-scored per person: mean and SD over all of that person's windows (all files/runs pooled, both classes; SD floor 1e-6). Label-free, so it is applied to test persons too. Not per file, because in ds004148 eyes open and eyes closed are separate files and per-file z-scoring would erase the label. |
| UBM-small, UBM-base | Token-mean embeddings (384 and 768 dims). |
| PERM-small, PERM-base | Same encoders with every parameter tensor's entries permuted, seed 7 (round 1 recipe). |
| UBM-small+HANDz, UBM-base+HANDz | Concatenation. **UBM-base+HANDz is the primary arm.** |
| PERM-small+HANDz, PERM-base+HANDz | Concatenation (kill test K1). |
| RF-HANDz | HANDz concatenated with 768 random ReLU features of HANDz: relu(Z·W + b), W ~ N(0, 1/d_HANDz), b ~ N(0, 1), seed 11 (kill test K2, matched width to UBM-base+HANDz). |
| Exploratory | HAND+UBM-base (raw HAND), UBMz-base+HANDz (UBM also z-scored per person). |

## 4. Probe (fixed in advance, identical for every arm and every N)

`StandardScaler` fitted on the training windows, then `LogisticRegression(penalty="l2", C=0.1, class_weight="balanced", solver="lbfgs", max_iter=3000)` (multinomial for sleep). **C = 0.1 is fixed for all N, arms and tasks**, because inner cross-validation with 1–2 people is meaningless. Sensitivity: the full curves for HANDz, UBM-base+HANDz, PERM-base+HANDz and RF-HANDz are rerun at C = 0.01 and C = 1. If a training draw lacks a sleep class, that class gets probability 0.

## 5. Learning curves

N ∈ {1, 2, 4, 8, 16, all}. For N ≤ 4: 40 random draws of N people from the pool (without replacement within a draw); N = 8 and 16: 20 draws; N = all: the whole pool (1 draw). Draws are generated once from `default_rng(1000 + N)` per task and shared by every arm (paired). Every model is scored on the full fixed test set.

## 6. Hypotheses and tests

Score s_arm(N) = mean test score over the draws at N. Small-N area: **AULC = (s(1) + 2·s(2) + s(4)) / 4** (trapezoid on log2 N, normalised to width 1). Δ = AULC(arm A) − AULC(arm B), paired. Pooled Δ = mean of the three tasks' Δ (kappa and AUC treated as commensurate units, as in past runs).

Uncertainty: hierarchical bootstrap, B = 2000. In each replicate, resample the test persons with replacement (per task) and the draws with replacement (per N), recompute every s(N), AULC and Δ. 95% percentile CI. One-sided p = (1 + #{Δ* ≤ 0}) / (B + 1).

**Confirmatory family (Holm, α = 0.05, 6 tests):**
- **H1 (primary):** pooled Δ AULC(UBM-base+HANDz − HANDz) > 0.
- H2, H3, H4: the same Δ in sleep, eyes open/closed and MI separately.
- H5: pooled Δ AULC(UBM-base+HANDz − PERM-base+HANDz) > 0.
- H6: pooled Δ AULC(UBM-base+HANDz − RF-HANDz) > 0.

**Shuffled-label null on the primary:** 200 reps. Each rep permutes the training labels within each training person (keeps each person's class balance), reruns HANDz and UBM-base+HANDz on the first 20 draws of each N ≤ 4, and records pooled Δ AULC. The observed statistic for this comparison is pooled Δ AULC on the same first 20 draws. p_null = (1 + #{null ≥ observed}) / 201. Pass needs p_null < 0.05.

**Secondary (not in the Holm family):**
- S1 (label-efficiency shape): pooled Δ(N ≤ 4 AULC) − pooled Δ(N = all), same bootstrap. The claim "UBM helps more with few labels" needs S1 > 0 with CI above 0.
- S2 (catch-up N): per task, the smallest N in the grid at which Δ(N) = s_{UBM-base+HANDz}(N) − s_{HANDz}(N) ≤ 0.005 for that N and every larger N. Reported as a number or "> all".
- S3: the same curves and AULC Δs for UBM-small+HANDz and PERM-small+HANDz.
- S4: every arm alone (HAND, HANDz, UBM-small, UBM-base, PERM-small, PERM-base): curves, AULC, and UBM vs PERM alone.
- S5: C sensitivity (section 4).
- S6: sleep balanced accuracy.
- S7 (only if time allows after everything above): attention pooling on UBM-base tokens and on PERM-base tokens, recipe fixed from CHECK readout `readouts.fit_attn` (4 learned queries, LayerNorm, dropout 0.1, AdamW lr 1e-3, wd 1e-2, 30 epochs, batch 256, class-balanced loss, seed 0), at N ∈ {1, 2, 4, all} on the first 10 draws, compared with UBM-base token mean on the same draws. No Holm; descriptive with bootstrap CI.

## 7. Kill tests (applied only if H1 passes)

- **K1 PERM:** Δ AULC(PERM-base+HANDz − HANDz) ≥ 50% of the H1 gain, or H5 fails Holm.
- **K2 dimensionality:** Δ AULC(RF-HANDz − HANDz) ≥ 50% of the H1 gain, or H6 fails Holm.
- **K3 single task:** dropping any one task leaves a mean Δ AULC ≤ 0 over the other two.

## 8. Verdict rules

- **BLOCKED:** data or compute prevents the primary from being run.
- **NULL:** H1 fails Holm, or the shuffled-label null fails, or pooled Δ < +0.010 (smallest effect worth having; realistic effects are a few hundredths).
- **KILLED:** H1 passes but K1, K2 or K3 fires.
- **STRONG:** H1 passes with pooled Δ ≥ +0.020, no kill fires, at least 2 of H2–H4 pass Holm, S1 > 0 with CI above 0, and Δ keeps its sign at C = 0.01 and C = 1.
- **WEAK:** H1 passes, no kill fires, STRONG not met.

## 9. Power estimate

Assumed (from scorecard CIs and typical small-N spread): per-draw SD of the paired score difference at N ≤ 4 ≈ 0.04 (sleep), 0.02 (EO/EC), 0.03 (MI); test-person sampling SE of the paired Δ ≈ 0.008, 0.004, 0.006. With 40 draws per N, per-task SE of Δ AULC ≈ 0.009, 0.005, 0.007, so pooled SE ≈ 0.0044. With Holm's worst-case α = 0.05/6 one-sided (z = 2.39) and 80% power (z = 0.84), the minimum detectable pooled Δ ≈ 0.014. So this test can see a gain the size of the scorecard's full-N UBM+HAND gain (+0.013 to +0.041), but not one under ~0.01. A true pooled effect of +0.02 gives ~95% power.

## 10. Predicted numbers (written before running)

| Task | HANDz s(1) / s(4) / s(all) | UBM-base+HANDz s(1) / s(4) / s(all) | Δ AULC |
|---|---|---|---|
| Sleep (kappa) | 0.50 / 0.62 / 0.70 | 0.52 / 0.65 / 0.74 | +0.025 |
| EO/EC (AUC) | 0.93 / 0.96 / 0.975 | 0.93 / 0.965 / 0.985 | +0.005 |
| MI (AUC) | 0.55 / 0.60 / 0.68 | 0.54 / 0.60 / 0.70 | −0.005 |

Pooled Δ AULC ≈ +0.008 (80% interval −0.01 to +0.025). PERM-base+HANDz Δ ≈ 0. Pooled Δ at N = all ≈ +0.02, i.e. I expect **no** label-efficiency shape (S1 ≤ 0): the UBM gain grows with N rather than shrinking. Predicted verdict: NULL 55%, WEAK 25%, KILLED 15%, STRONG 5%.

## 11. Fallbacks and housekeeping

- If UBM-base embeddings cannot be completed for all three tasks, the primary arm becomes UBM-small+HANDz (and PERM-small+HANDz for K1), logged in `docs/deviations.md` before any result is seen.
- If a person's files fail to load, that person is dropped before the test/pool split is drawn; logged.
- One fresh process per person; atomic writes; resumable; embeddings cached once.
- Public, consented, de-identified data only. No re-identification, no diagnosis claims. UBM weights CC BY-NC 4.0: non-commercial research. CPU only.
