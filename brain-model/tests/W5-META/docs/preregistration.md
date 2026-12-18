# Pre-registration: W5 within-lab sleep meta-analysis

Session: UBM discovery round 2, parallel test "the within-lab sleep gain, nailed down".
Written 2026-12-17, before any score (kappa, F1, accuracy or any label-based statistic) was computed on any feature built by this session. At the time of writing, five test nights (one per lab) had been built only to check loaders and file contents: shapes, channel lists and the stage counts of the sampled epochs. No probe was fitted. The SHA-256 of this file is in `docs/00_hashes.txt`. Every later change goes in `docs/deviations.md`, with a note on whether results had been seen.

## 1. Question

Within a single lab, with people held out, does frozen UBM-base add to strong handcrafted sleep features (HAND+HANDz) for AASM 5-stage scoring? Is the gain real across labs, how big is it, and what is it made of? Earlier estimates, all found piecemeal with different baselines, are home-turf +0.037, W3 mouse within-lab +0.02 to +0.06, W4 label efficiency full N +0.019, W4 UBMz +0.035 (Surrey) and −0.007 (ds007181), and W4 edges about +0.03 over HAND+HANDz at every age.

Out of scope, because other sessions own it: cross-lab transfer (W3 cross-lab human sleep), wake vs N1 onset (W4 sleep onset), and EOG/EMG-removed single-channel staging (W5 single-channel). Here EOG/EMG appear only as a kill-test baseline.

## 2. Datasets: inclusion rule and the fixed list

**Inclusion rule**, applied to every adult sleep dataset found in `datasets_v3.csv`, `known_bad_v3.md` and a fresh S3 listing:
1. Adult humans, whole-night PSG recorded outside an MR scanner.
2. Expert 5-stage labels per 30-s epoch (AASM, or R&K with N4 mapped to N3) in machine-readable files.
3. At least 2 scalp EEG channels from {F3, F4, C3, C4, O1, O2} with a mastoid reference, plus EOG and chin EMG.
4. Licence CC0 or CC BY, reachable on an allowed host (S3 openneuro.org or Hugging Face), and not marked "do not use" in known_bad_v3.
5. At least 15 people with a usable night.
6. One dataset per lab. When a lab has several, use the largest.

**Included (5 labs), each analysed on its own:**

| lab | dataset | host / licence | people available | channels (EEG; EXG) | labels |
|---|---|---|---|---|---|
| BOAS | ds005555 (Bitbrain, Spain) | S3, CC0 | 100 people (128 nights) | F3 F4 C3 C4 O1 O2; EOG, EMG | `stage_hum` (human consensus); code 8 is treated as unscored |
| ZAN | ds007181 (zoster-associated neuralgia study, China) | S3, CC0 | 59 | F3 F4 C3 C4 O1 O2 (contralateral mastoid); E1, E2, chin | 3-scorer majority vote |
| SURREY | ds005207 (Surrey cEEGrid PSG) | S3, CC0 | 19 PSG nights | F3 F4 C3 C4 O1 O2 (A1/A2); EOG1, EOG2, EMG | Sleep profile (N4 mapped to N3) |
| HMC | Haaglanden MC, via dronefreak/HMC-Sleep-Staging | Hugging Face, CC BY 4.0 (original licence file shipped) | 151 | F4 C4 O2 C3; E1, E2, chin | AASM technicians |
| EESM19 | ds005185 (Aarhus ear-EEG study, PSG nights) | S3, CC0 | 20 | F3 C3 O1 F4 C4 O2, re-referenced to the contralateral mastoid; EOGl, EOGr, EMGl−EMGr | `Scoring1` (code key from the dataset's own createBIDSs1.m: 1 W, 2 REM, 3 N1, 4 N2, 5 N3, other = unscored) |

ds007181 and "ZAN" are the same dataset (zoster-associated neuralgia). The user's suggested list named it twice, so the lab count stays at 5. Patient/control group is never used as a target or covariate.

**Excluded, with the reason:**
- EESM17 (ds004348) and EESM23 (ds005178): same Aarhus lab as EESM19 (rule 6).
- ds003768, ds005127 and ds003574: EEG recorded during fMRI in the scanner (rule 1).
- ds005530: no stage labels in its events files (rule 2).
- ds006695: forehead patch only (known_bad_v3).
- ds004902: resting EEG, not sleep.
- maia-grupo25/sleep-edfx-data and braindecode/isruc-sleep: no licence (known_bad_v3 says do not use).
- dronefreak/Sleep-Accel: no EEG.
- PhysioNet (Sleep-EDF, CAP), NSRR (SHHS, MrOS, CFS and others) and MASS: blocked host or registration needed. These go on the by-hand list in the README.

**Nights.** One night per person. People are taken in a fixed seeded order (`code/make_lists.py`, seed 20261217, written to `meta/order_<lab>.txt` before this file). A night is built only if it loads and passes QC: at least 3 runs (see §3) and at least 30 anchors with a valid stage. The first **50** people that pass are used in BOAS, ZAN and HMC. SURREY and EESM19 use everyone who passes (at most 19 and 20). In BOAS the night is the person's lowest-numbered PSG night. In EESM19 it is the first of ses-001..004 whose 12 needed channels are all finite. If a lab ends with fewer than 15 usable people it is dropped and logged. The meta-analysis needs at least 3 labs, or the verdict is BLOCKED.

## 3. Features (fixed)

**Epoch sampling, label-free.** The cost of base is fixed, so each night is subsampled by a rule fixed in advance. The scored record runs from the first to the last validly staged epoch. It is cut into 6 equal sixths, and in each sixth one run of 16 consecutive 30-s epochs starts at a seeded random offset (`crc32(lab/unit)`). The inner 12 epochs of each run are **anchors**. Anchors are scored, and each has its full ±2-epoch context inside the run. That gives 96 embedded epochs and at most 72 anchors per night. Anchors with an invalid stage are not scored but still serve as context. Stages are kept in their natural proportions, so kappa is the ordinary, unbalanced kappa.

**HAND.** The W4 edges `lib.hand_sleep`, unchanged: per-channel spectral, Hjorth, slope, entropy, SEF, PAF, skew and kurtosis features, a sleep-expert block (slow-oscillation fractions and amplitudes, spindle envelope, ratios) and coherence (all pairs, plus the homologous pairs the lab has), on the 30-s epoch in µV. That is 206 features with 6 channels and 134 in HMC. HAND keeps raw amplitude on purpose.

**HANDz.** HAND z-scored per night with label-free whole-night statistics: the mean and SD over 150 epochs evenly spaced across the scored record.

**EXG** (kill tests only). W4 edges `exg_features` on EOG(s) and chin EMG. EXGz is z-scored the same way as HANDz.

**UBM.** `universal_brain.load_encoder("small"|"base", device="eeg")` plus `load_processor`, fed the lab's scalp EEG channels with standard 10-05 positions. Readout is the token mean of two 8-s windows at onset+7 s and onset+15 s, averaged (CHECK home-turf / W4). **PERM** is the same encoder with every weight tensor permuted within itself (seed 7, as in round 1's amber run). **UBMz and PERMz** are embeddings z-scored per night with label-free whole-night statistics: the mean and SD over all 96 embedded epochs of that night. Those epochs come from 6 runs spread label-free over the night. The label-balanced sample W4 used is not used here.

**HMC harmonisation (fixed).** HMC has two hardware filter settings (35 Hz and 128 Hz low-pass). Every EEG and EOG channel is low-passed at 35 Hz before HAND and UBM, and chin EMG is high-passed at 1 Hz.

**Context (every arm).** Each block of per-epoch features is concatenated at offsets 0, −1, +1, −2, +2 (5× width). Time features are the exception and enter without context.

**Time features** (K5 only): hours since the start of the scored record, its square, and the fraction of the record elapsed.

## 4. Arms and probe

Probe for every LR arm: StandardScaler, then L2 logistic regression with C = 0.1, `class_weight="balanced"`, lbfgs, max_iter 2000. Settings are fixed, with no tuning (as in W4 UBMz). Cross-validation is 5-fold GroupKFold by person within each lab, with the same seeded folds for every arm.

| id | features (all with ±2 context) |
|---|---|
| A0 | HAND + HANDz (baseline) |
| A1 | A0 + UBM-base |
| A2 | A0 + UBMz-base |
| A3 | A0 + PERM-base |
| A4 | A0 + PERMz-base |
| A5 | A0 + UBM-small |
| A6 | A0 + UBMz-small |
| A7 | A0 + PERM-small |
| A8 | A0 + PERMz-small |
| E0 / E1 | A0 + EXG + EXGz, without / with UBM-base |
| T0 / T1 | A0 + time features, without / with UBM-base |
| G0 / G1 | tuned LightGBM on A0, without / with UBM-base reduced to 32 PCs per epoch (PCA fit on the training fold), then context |

**GBM tuning (pre-registered).** Multiclass LightGBM, learning rate 0.05, up to 2000 rounds, feature_fraction 0.5, bagging 0.8, min_child_samples 20, class_weight balanced. num_leaves is chosen from {15, 63}, and the number of rounds by early stopping on an inner person-held-out 20% split of the training fold (best multi-logloss). The model is then refit on the whole training fold with the chosen settings. G0 and G1 use the identical procedure.

## 5. Statistics

**Per lab.** κ is Cohen's kappa over all out-of-fold anchors of the lab. Δκ(arm) = κ(arm) − κ(A0). The per-lab SE and 95% CI come from a subject-level bootstrap: 2000 resamples of people with replacement, recomputing both kappas on the resampled epochs with paired resamples.

**Meta-analysis.** Random effects, DerSimonian–Laird τ², with the per-lab bootstrap variance as the within-lab variance. The **primary CI is Hartung–Knapp–Sidik–Jonkman** (t with k−1 df), because k = 5 is small. The plain DL z-interval is also reported. Heterogeneity is reported as Q, I² and τ².

**Primary test (P).** Both must hold:
- P1: pooled Δκ(A1 − A0) > 0, with the 95% HKSJ CI excluding 0.
- P2: pooled [Δκ(A1) − Δκ(A3)] = pooled κ(A1) − κ(A3) > 0, with the 95% HKSJ CI excluding 0. Learned weights must beat scrambled weights.

**Smallest effect of interest: +0.015 κ.** Equivalence-style reporting:
- If the 90% HKSJ CI of the pooled Δ lies inside (−0.015, +0.015), the gain is "practically zero".
- If the 95% lower bound exceeds +0.015, the gain is "at least the SESOI".
- If the 90% CI's upper bound is below +0.015, the gain is "smaller than the SESOI" (one-sided TOST).

**Shuffled-label null (per lab, 200 reps).** Stage labels are permuted within each person, across that person's anchors. A0 and A1 are refit with the same folds and Δκ is recorded. The per-lab p is (1 + #{null Δ ≥ observed Δ}) / 201. This is descriptive and calibrates whether the extra columns alone can produce a Δ.

**Secondary tests.** Each is pooled the same way (HKSJ) and two-sided, with Holm correction over these 8:
- S1–S3: per-stage F1 gain, A1 − A0, for N1, N3 and REM (W and N2 reported too).
- S4: tuned GBM, κ(G1) − κ(G0).
- S5: UBMz vs UBM, κ(A2) − κ(A1).
- S6: base vs small, κ(A1) − κ(A5).
- S7: small alone, κ(A5) − κ(A0).
- S8: UBMz-base, κ(A2) − κ(A0).

PERMz (A4, A8) and small PERM (A7) are reported descriptively as twins of A2, A6 and A5.

**Concentration (descriptive, also feeds K3).**
- Per-person κ for A0 and A1, and the distribution of per-person Δ (median, IQR, fraction > 0).
- Leave-top-two-out: in each lab, drop the two people with the largest per-person Δ, recompute the lab Δ, and re-pool.
- In each lab, the minimum lab Δ over all leave-two-people-out pairs.

**Kill tests.** Each one fires on its own; Δ_P is the pooled primary point estimate.
- **K1 (PERM).** The P2 CI includes 0, or Δ(PERM-base) ≥ Δ(UBM-base).
- **K2 (tuned HAND).** Pooled κ(G1) − κ(G0) < ½·Δ_P. The gain largely disappears over a tuned GBM.
- **K3 (N3 in a few people).** Both hold: (i) N3 has the largest pooled per-stage F1 gain of the five stages, and (ii) the leave-top-two-out pooled Δ < ½·Δ_P.
- **K4 (EOG/EMG).** Pooled κ(E1) − κ(E0) < ½·Δ_P.
- **K5 (time of night).** Pooled κ(T1) − κ(T0) < ½·Δ_P.
- **K6 (one lab).** Leave-one-lab-out: if dropping any one lab moves the pooled point below ½·Δ_P (or below 0), K6 fires. LOLO CIs are reported too.

**Verdict rule (mechanical).**
- **BLOCKED**: fewer than 3 labs usable.
- **NULL**: P1 fails. If P1 passes on the DL z-interval but not on HKSJ, the write-up says so, but the verdict is still NULL.
- **KILLED**: P1 passes but P2 fails (K1), or any of K2–K6 fires.
- **STRONG**: P1 and P2 pass, no kill fires, and the pooled point ≥ +0.015.
- **WEAK**: P1 and P2 pass, no kill fires, and the pooled point < +0.015.

## 6. Power

These are planning numbers from earlier sessions. W4 edges' ds007181 Δ CI was ±0.033 with 22 people and about 180 balanced epochs per person. Scaled to 50 people × about 72 anchors, the per-lab SE is roughly 0.013 in BOAS, ZAN and HMC, and about 0.020 in SURREY and EESM19.

A simulation (`code/power.py`, 20,000 draws, DL plus HKSJ, five labs with those SEs, estimated variances on 30 df) gives power for P1 to exclude 0:
- true pooled Δ = +0.030: 0.90 with τ = 0, 0.78 with τ = 0.010;
- true Δ = +0.020: 0.62 and 0.48;
- true Δ = +0.015: 0.41 and 0.31.

So this design can confirm an effect of about +0.03 but has well under even odds of confirming one at the SESOI. A null here doesn't rule out +0.015. That is why the equivalence-style reporting matters.

## 7. Predictions (written before any score)

- Pooled Δκ(A1 − A0) = **+0.022** (plausible range +0.010 to +0.035). I² about 40%. HMC is likely smaller, because its 35 Hz low-pass removes some of what UBM uses, and it has only 4 channels.
- Δ(PERM-base) ≈ −0.010, so P2 passes if P1 does.
- UBMz-base ≈ UBM-base (±0.01). Small ≈ 0.6 × base.
- The gain sits mostly in N1 and REM F1 (+0.02 to +0.04), and N3 is small, since the baseline keeps raw amplitude.
- Tuned GBM: G0 beats A0 by about 0.01–0.02, and S4 shrinks to about +0.01 (a K2 risk).
- EOG/EMG baseline: Δ shrinks to about +0.01 (a K4 risk, as in W4 UBMz).
- Time features: Δ barely changes.
- Verdict probabilities: WEAK 0.35, KILLED 0.30 (most likely via K2 or K4), NULL 0.20, STRONG 0.15.

## 8. Execution

- `code/build.py`: one fresh process per night, atomic and resumable, run by `code/run_build.sh` (2 workers × 2 threads).
- `code/analyze.py`: all fits, bootstraps, meta-analysis, nulls and kills. It has a `--dry` mode on synthetic data, and its hash is appended to `00_hashes.txt` before it touches real features.
- `code/rerun_all.sh`: one script for everything.
- Outputs: `results/`, plus a forest plot.

Rules: public, consented, de-identified data only. No medical or diagnostic claims, and no use of patient/control labels. CPU only. Weights are CC BY-NC, so this is non-commercial method research.
