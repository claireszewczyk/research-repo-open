# X1 EEG-to-fMRI cross-modal prediction: preregistration

Version 1, 2026-12-18. Written after the data-reachability pre-flight and a technical test of the extraction code on one person per dataset (metadata, shapes and timing only: no EEG→BOLD model was fit and no correlation was computed). Hashed into `docs/00_hashes.txt` before the first real fit. The analysis code (`code/analysis.py`, `code/extract.py`, `code/clean_eeg.py`) is hashed with it; any later change goes in `deviations.md` before I look at the affected results.

## Question

In public simultaneous EEG-fMRI data, does a frozen UBM-EEG embedding of the EEG predict moment-to-moment BOLD in large brain networks, in people the model has never seen, better than classic EEG-informed-fMRI band-power features?

## Data (pre-flight done; all CC0, public, consented, de-identified)

| | D1 primary: Rennes | D2 replication: Penn State |
|---|---|---|
| OpenNeuro | ds002336 (XP1, 10 people) + ds002338 (XP2, 17 people), same lab, pooled | ds003768 (33 people) |
| Licence | CC0 (dataset_description.json) | CC0 |
| Task | motor imagery / neurofeedback blocks (20 s rest / 20 s task), motor localiser | eyes-closed rest (2 × 10 min) and sleep (first 2 × 15-min runs per person) |
| EEG | 64-ch BrainAmp MR, the lab's own gradient (AAS, 21 volumes) + BCG corrected derivative `eeg_pp`, 200 Hz | 32-ch BrainAmp MR raw 5 kHz; I correct it: AAS gradient subtraction (21-volume sliding template, scanner-synced R128 triggers), 70 Hz low-pass, 200 Hz, BCG AAS (21-beat template on ECG R-peaks; MNE QRS detector, fallback spectrum-guided detector; run excluded if R-peaks implausible) |
| fMRI | fMRIPrep derivatives (openneuro-derivatives bucket): fsLR-91k CIFTI + confounds. TR 2 s (XP1) / 1 s (XP2) | fMRIPrep fsLR-91k CIFTI + confounds, TR 2.1 s |
| Inventory | 27 people, 134 candidate runs, 9.2 GB | 33 people, 127 candidate runs, 40.6 GB |

Different labs, scanners, EEG systems (64 vs 32 ch), states (task vs rest/sleep) and EEG cleaning (lab vs mine). Each is analysed on its own; labs are never mixed in a fold.

**Alignment (fixed from marker metadata only, no outcome look).** Penn State: R128 count must equal BOLD volumes (else run excluded); marker k = volume k. Rennes: (A) if R128 count = BOLD volumes, marker k = volume k; (B) standard protocol runs (first S 2 marker at 20 s, first R128 within one TR of segment start): the README says the scan began 2 s before protocol start, so volume of marker at EEG time t = round((t + 2)/TR); (C) otherwise excluded. Volume mid-time (slice-timing reference 0.5) is the target time.

**Run exclusions.** Extraction error, alignment rule C, mean FD > 0.5 mm, fewer than 100 usable volumes. People with no usable run drop out.

## Targets (fMRI)

Mean BOLD over grayordinates of 6 networks: Yeo-7 **visual, somatomotor, dorsal attention, salience/ventral attention, default** (fsLR-91k labels from hcp_utils) and **thalamus** (CIFTI thalamus L+R). Global signal (all 91k grayordinates) is a separate nuisance target (also limbic and frontoparietal, reported only). Per run: drop non-steady-state volumes and volumes without full EEG lag coverage (first ~17 s), regress 24 motion parameters + fMRIPrep cosine high-pass + linear trend, z-score over the run's usable volumes.

## Predictors (EEG), all on 8-s windows every 4 s, window centres c

- **HAND**: per EEG channel (common average reference), Welch log absolute power and log relative power (/1–45 Hz) in delta 1–4, theta 4–8, alpha 8–13, beta 13–30, gamma 30–45 Hz (10 × channels). HAND = raw log values; **HANDz** = z-scored per run (all windows of the run, label-free).
- **UBM**: UBM-small EEG encoder (frozen; universal_brain 0.1.1, `load_encoder("small", device="eeg")` + `load_processor`: 200 Hz, 0.1–75 Hz, notch, robust scaling, clamp 20; 0.5-s patches, 16 time tokens per window). Readout = mean over all tokens (384) + mean over tokens of 5 scalp regions (frontal, temporal, central, parietal, occipital) = 2,304 dims, z-scored per run.
- **PERM**: the same encoder with weights permuted within each tensor (torch generator seed 7).
- **UBM+HAND**, **PERM+HAND**: concatenation (UBM / PERM with HANDz).
- Nuisance / kill sets: **VIG** (log posterior alpha − log frontocentral theta, 1 dim), **CARD** (heart rate and RR s.d. per window from R-peaks), **GRAD** (log EEG power within ±0.5 Hz of slice-frequency harmonics), **TASK** (Rennes: 20-s task boxcars from S 2 markers, HRF-convolved), **UBMnft / HANDnft** (frontal and temporal channels removed; UBM re-embedded on the reduced montage).

**Temporal model (primary).** Each family is reduced to its first 128 principal components (PCA fit on training people only; families with ≤ 128 dims are used whole), then sampled at lags 4, 7, 10 and 13 s before each volume's mid-time (window centres; together covering the preceding ~17 s), i.e. an FIR design of 4 × 128 columns per family. **Secondary:** canonical double-gamma HRF convolution instead of lags; HAND without PCA (HANDfull, 630/300 dims).

## Model

Ridge regression, no intercept (targets are z-scored per run), columns standardised on the training set, alpha ∈ 10^{0, 0.5, …, 6} chosen per target by inner 3-fold leave-people-out CV (MSE) on training people. Outer: 5-fold leave-people-out (folds stratified by cohort in D1; seed 20261218). Metric: Pearson r between predicted and actual target time course per held-out run, averaged over the person's runs, then over the 6 networks → one number per person.

## Primary test

Per dataset, Δ = mean over people of r(UBM+HAND) − r(HAND*), where HAND* is whichever of HAND and HANDz has the higher held-out mean r in that dataset (chosen after the fact in HAND's favour, which can only make the test harder for UBM). Co-primary: r(UBM) − r(HAND*).

- Inference: bootstrap over people (10,000 resamples), one-sided p for Δ > 0, 95% CI. **Holm** correction across the 4 primary tests (2 contrasts × 2 datasets).
- Time-shifted null: predictions circularly shifted against the fMRI within each run by a random amount ≥ 60 s from either end, 1,000 reps, for r(UBM+HAND) and for Δ.

**A dataset passes** if Δ(UBM+HAND − HAND*) ≥ **0.03**, Holm-adjusted p < 0.05, shift-null p < 0.05 for r(UBM+HAND) and for Δ.

## Kill tests (applied in each dataset that passes)

| | Test | Fires if | Consequence |
|---|---|---|---|
| K1 | PERM | Δ(UBM+HAND − PERM+HAND) < 0.015 or bootstrap p ≥ 0.05 | KILLED |
| K2a | cardiac + gradient residual | Δ with CARD+GRAD added to both models < 50% of primary Δ | KILLED |
| K2b | global signal | Δ on GS-regressed network targets ≤ 0 → KILLED; between 0 and 50% of primary Δ → WEAK | |
| K2c | motion | UBM+HAND beats HANDz at predicting FD by more than 2 × primary Δ AND Δ on strictly cleaned targets (+aCompCor, CSF, WM, FD>0.5 spikes) < 50% of primary Δ | KILLED |
| K3 | eye / muscle | Δ(UBMnft+HANDnft − HANDnft) < 50% of primary Δ | KILLED |
| K4 | single slow vigilance factor | Δ with VIG added to both < 50% of primary Δ, or UBMpc1+HAND (UBM reduced to 1 PC) gets ≥ 80% of primary Δ | WEAK ("one slow factor") |
| K5 | a few people | mean Δ after dropping the 3 people with the largest Δ < 0.01, or < 60% of people with Δ > 0 | WEAK |
| K6 | task state (D1) | Δ with TASK added to both < 50% of primary Δ | WEAK ("task-state decoding") |

## Verdict rule

- **STRONG**: both datasets pass, no kill fires, no WEAK downgrade.
- **WEAK**: one dataset passes and survives its kills; or both pass with a downgrade; or Δ > 0 with Holm p < 0.05 in both datasets but Δ < 0.03 in at least one.
- **KILLED**: a dataset passes but a kill fires (the kill is named in the headline).
- **NULL**: otherwise.
- **BLOCKED**: data not usable.

## Secondary (descriptive, no verdict weight)

Per-network Δ and global signal; HRF instead of FIR; HANDfull baseline; within-person (leave-one-run-out inside each person with ≥ 3 runs, 32 PCs per family) vs across-person; rest vs sleep runs (D2); task-block alignment sanity check (D1); UBM-base on D1 only if CPU time allows (not required).

## Power

D1 n = 27 people, D2 n = 33. If the person-level SD of Δ is 0.04, SE ≈ 0.008 (D1) / 0.007 (D2): power > 0.95 to detect a true Δ = 0.03 at one-sided α = 0.0125 (worst Holm step). If the SD is 0.08, power ≈ 0.6–0.7. The number of volumes per person (≈ 1,200–1,600) makes per-person r estimates stable (SE of r per run ≈ 0.06–0.1 before averaging).

## Predicted numbers (my honest priors)

| | D1 Rennes | D2 Penn State |
|---|---|---|
| r(HAND*) held-out, mean over 6 networks | 0.10 | 0.15 (sleep/drowsiness makes alpha–BOLD coupling strong) |
| Δ(UBM+HAND − HAND*) | +0.010 | +0.015 |
| Δ(UBM − HAND*) | −0.01 | 0.00 |
| Δ(UBM+HAND − PERM+HAND) | +0.01 | +0.015 |
| Best UBM network | thalamus / visual | thalamus / visual |
| P(STRONG) | ≈ 15% | |

Earlier work (about 50 tests) found UBM-EEG informative but redundant with good handcrafted features, so a gain ≥ 0.03 in both datasets would be a real departure.

## Constraints

CPU only, frozen encoder-only weights (CC BY-NC, non-commercial), $0 GPU. No re-identification, no person matching, no diagnosis. Raw files deleted after features are cached; features stay local (too large for the Drive connector).
