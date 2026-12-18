# P-C recording-setup detector: preregistration

Written 2026-12-17, before any features, embeddings or classifier results existed. The SHA-256 of this file, the premortem and the analysis code is in `docs/00_hashes.txt`.

**What was seen before writing this:**
- dataset sidecars (`*_eeg.json`, `channels.tsv`, `participants.tsv`)
- one recording per dataset, loaded only to check channel mapping, duration and loadability (`results/pilot_loadcheck.json`)
- one encoder timing run on one recording (embedding shape only, no labels)

No classifier was fit and no label was predicted.

## Question

Does frozen UBM identify the acquisition properties of unseen people's EEG better than a strong handcrafted QC feature set? And does that survive once the obvious giveaways are removed?

This is about recording setups only: dataset/site, amplifier manufacturer, mains frequency and reference scheme. It is never about people. Nothing here identifies, matches or links individuals. There is one recording per person, so every split holds people out, and no person-level target is ever fitted.

## Data (OpenNeuro S3, all CC0, public, de-identified)

There are 10 datasets and 12 subjects per dataset. The subjects are the first 12 in sorted order that match the filter and have the named task file, with one recording each, so N = 120. Each recording contributes up to 180 s, starting 10 s in (from 0 s if the file is shorter than 70 s).

| dataset | manufacturer | mains | native fs | reference (sidecar) | T4 class | rest/task | task entity |
|---|---|---|---|---|---|---|---|
| ds002778 | BioSemi | 60 | 512 | n/a (unreferenced bdf, CMS/DRL) | CMS/DRL | rest | rest (healthy controls sub-hc* only) |
| ds003775 | BioSemi | 50 | 1024 | average | average | rest | resteyesc, ses-t1 |
| ds005662 | BioSemi | 50 | 2048 | CMS/DRL | CMS/DRL | task | video |
| ds006547 | Brain Products | 60 | 500 | FCz | vertex | task | visual |
| ds005385 | Brain Products | 50 | 1000 | FCz | vertex | rest | EyesClosed, ses-1 |
| ds007609 | EGI (Net Amps 300) | 60 | 500 | average (shared preprocessed: CleanLine, 0.1-50 Hz) | average | rest | rest |
| ds004444 | EGI (GES400) | 50 | 1000 | Cz | vertex | task | smrbmi (run 1) |
| ds005815 | Neuroscan | 60 | 1000 | A1/A2 (hardware 60 Hz notch) | ears (excluded from T4: only 1 dataset) | rest | rest1 |
| ds006839 | Neuroscan | 50 | 1000 | FCz | vertex | rest | resting |
| ds004626 | Neuroscan | 50 | 1000 | between Cz and CPz | vertex | task | DotProbe |

The design is balanced on purpose:
- Every manufacturer has exactly one 60 Hz dataset and exactly one task dataset.
- Manufacturer, mains frequency and rest/task are therefore not aliases of each other.

Manufacturer labels come from the sidecar `Manufacturer` field. ds007609 leaves it empty and its model name says Net Amps 300 (EGI); that inference is logged.

Datasets swapped during preflight, before this file was written:
- ds006801 dropped: Fz is its reference, so the channel is absent.
- ds005863 dropped: no T8 and a broken header pointer.
- ds004519 dropped: epoched .set file.

## Harmonisation (primary = FULL)

Always applied:
- 18 channels: the 10-20 set without Cz, because Cz is an online reference or absent in several sets. Fp1 Fp2 F7 F3 Fz F4 F8 T7 C3 C4 T8 P7 P3 Pz P4 P8 O1 O2.
- Channel mapping:
  - Names are used directly where possible, with T3/T4/T5/T6 mapped to T7/T8/P7/P8.
  - BioSemi A1..B32 coding uses the standard biosemi64 order.
  - EGI-129 uses the standard published 10-20 equivalents (E22 E9 E33 E24 E11 E124 E122 E45 E36 E104 E108 E58 E52 E62 E92 E96 E70 E83).
  - EGI-256 uses the nearest electrode on the unit sphere. This residual montage difference is part of what EGI "is" and is logged.
- Resample to 200 Hz (polyphase), then remove each channel's DC offset (median).

The FULL steps, in order:
1. CAR: re-reference to the common average of the 18 channels.
2. FILT: 0.5-45 Hz Butterworth band-pass (4th order, zero-phase) plus notches at both 50 and 60 Hz (Q = 30) for every recording, so the notch itself is not a giveaway.
3. Z: z-score each channel over the recording.

The UBM processor then applies its own 50+60 Hz notch, 0.1 Hz high-pass and robust scaling, separately for each recording. This is the processor's built-in behaviour and is the same for every arm.

**What can still differ after FULL** (logged, not removed):
- residual 45-100 Hz content where the 45 Hz low-pass rolls off
- spectral shape inside 0.5-45 Hz (amplifier noise floor, original hardware filters, prior software filtering in ds007609)
- inter-channel correlation structure from the original reference and cap geometry, which a CAR does not fully undo
- artefact rates that depend on the task
- electrode type (active vs passive) and impedance
- the native sampling rate's anti-alias filter
- recording duration (ds005815 gives about 77 s; the others give 180 s)

## Ablation ladder (kill test)

The same pipeline is run with harmonisation steps removed or added:

| config | steps |
|---|---|
| L0_none | resample + DC only |
| L1_car | + CAR |
| L2_car_filt | + CAR + FILT |
| FULL | + CAR + FILT + Z (primary) |
| noCAR | FILT + Z |
| noFILT | CAR + Z |

The ladder is run for UBM-base, PERM-base and HAND-QC on T1 and T2. UBM-small and PERM-small are run on FULL only (compute).

## Targets (each a separate pre-registered task)

- **T1, dataset/site identity (10 classes), subject held out.** Stratified 5-fold over recordings (seed 0). One recording per person, so no person is in both train and test. Secondary.
- **T2, amplifier manufacturer (4 classes), dataset held out.** Leave-one-dataset-out over the 10 datasets: train on 9 datasets and predict the manufacturer of the 12 recordings of the held-out one. Every manufacturer has 2-3 datasets, so the held-out dataset's manufacturer is always present in training through other datasets with a different mains frequency and/or rest-task status. **Primary.**
- **T3, mains frequency 50 vs 60 Hz, dataset held out.** Leave-one-dataset-out over the 10 datasets. Secondary.
- **T4, original reference class, dataset held out.** Leave-one-dataset-out over 9 datasets (ds005815 excluded) in 3 classes: CMS/DRL (2 datasets), average (2), vertex Cz/FCz/CPz (5). Secondary; feasibility is limited.

## Arms (recording-level features)

| arm | features |
|---|---|
| HAND-QC | 139 expert QC features on the harmonised signal, from 8-s windows averaged over the recording (code/pclib.py `hand_qc`): log-PSD and relative log-PSD in 2-Hz bins 1-95 Hz; aperiodic slope 2-40 and 45-95 Hz; line-noise residuals at 50 and 60 Hz (peak vs flank, mean/max/channel spread, 50-minus-60); high-frequency noise floor 35-45/45-70/70-95 Hz (absolute, relative, channel spread); amplitude moments (log SD, spread, max/median, skew, kurtosis, quantile ratios, line length); inter-channel correlation structure (mean, SD, percentiles, top eigenvalue fractions, near vs far pairs); flat and bridged channel fractions; temporal stationarity |
| HAND-QCz | the 87 level-free HAND-QC features: those flagged `level_free` (relative spectra, slopes, ratios, shape statistics, correlations), with every absolute-level feature dropped |
| UBM-small, UBM-base | frozen encoder; mean over tokens, then mean over the recording's 8-s windows (384 and 768 dims) |
| PERM-small, PERM-base | same networks with every parameter tensor's entries permuted (seed 7); identical preprocessing |
| UBM+HAND-QC | UBM-base concatenated with HAND-QC |

## Classifiers (every arm, both reported)

Both are tuned by inner cross-validation with the same grouping as the outer split: leave-one-dataset-out inside the training datasets for T2-T4, and stratified 4-fold for T1. Inner-CV score is balanced accuracy.

- **LR:** standardise, then L2 logistic regression with balanced class weights, C ∈ {0.001, 0.01, 0.1, 1, 10}.
- **GBM:** LightGBM with balanced class weights, learning rate 0.05, min_child_samples 5, colsample 0.5, grid num_leaves ∈ {4, 8} × n_estimators ∈ {100, 300}.

## Primary test (T2)

Balanced accuracy is computed on the 120 pooled out-of-fold predictions. Chance is 0.25.

- **Δ1** = BA(UBM-base, LR) − BA(best HAND), where best HAND is the maximum over {HAND-QC, HAND-QCz} × {LR, GBM}. This deliberately favours HAND. UBM's readout is fixed as LR, the readout used throughout the project.
- **Δ2** = BA(UBM+HAND-QC, clf\*) − BA(HAND-QC, clf\*), where clf\* is whichever of LR and GBM scores higher for HAND-QC alone.

Inference uses a cluster bootstrap over datasets: 2,000 resamples of the 10 datasets with replacement, recomputing pooled BA. The one-sided p is the fraction of resampled Δ ≤ 0. The p-values for Δ1 and Δ2 are Holm-corrected (family of 2).

**Shuffled-label null.** Manufacturer labels are permuted across datasets (keeping class counts 3/2/2/3) 200 times. The full leave-one-dataset-out pipeline is re-run each time for the arm in question: UBM-base LR, UBM+HAND-QC clf\*, and best HAND as reference. p_null = (1 + #null ≥ observed) / 201. To keep the null affordable, each null replicate uses fixed hyper-parameters: the setting chosen most often across the observed run's outer folds for that arm (no inner tuning inside the null).

**UBM above PERM.** BA(UBM-base) − BA(PERM-base) under LR, with a cluster-bootstrap 95% CI.

## Verdict rules (applied mechanically)

- **STRONG:** Δ1 ≥ +0.05 with Holm p < 0.05, p_null < 0.05 for UBM-base, UBM−PERM ≥ +0.05 with CI lower bound > 0, and no kill test triggered.
- **WEAK:** not STRONG, and either Δ2 ≥ +0.02 with Holm p < 0.05, or Δ1 > 0 with Holm p < 0.05. Also needs p_null < 0.05 for the arm that passed, UBM−PERM CI lower bound > 0, and no kill test triggered.
- **NULL:** neither.
- **KILLED:** a STRONG or WEAK pass with any of these triggered:
  - K1: PERM-base within 0.02 of UBM-base on T2, or the UBM−PERM CI includes 0.
  - K2: the UBM advantage over HAND on T2 disappears (Δ ≤ 0) when scored only on the 6 rest datasets' predictions.
  - K3: the UBM advantage exists only without harmonisation. Δ1 under FULL ≤ 0 while Δ1 under L0 > 0 counts as "UBM keys on giveaways", but this cannot rescue a FULL failure.
- **BLOCKED:** data or compute failure prevents the primary.

## Kill tests and diagnostics

- K1 PERM matching UBM: see above, on every target.
- K3 harmonisation ladder: T1 and T2 balanced accuracy per config for UBM-base, PERM-base and HAND-QC (LR and GBM).
- **K4, held-out datasets vs held-out subjects.** T2 is re-run with stratified 5-fold over recordings, so the test datasets are seen in training. The memorisation gap is BA(subject holdout) − BA(dataset holdout) for each arm. If UBM wins only when the dataset is seen, it is memorising datasets, not detecting setups.
- K2 task vs rest:
  - T2 BA restricted to the rest datasets' predictions.
  - A rest-vs-task classifier, dataset held out, for every arm, to show how much task/rest leaks.
  - The per-dataset confusion table.

## Mismatch flag demo (exploratory, not part of the verdict)

- **(a) T1 setting:** in each outer test fold, 10% of test recordings get a wrong dataset label (random other dataset; 20 seeds). The flag score is 1 − p(assigned label). We report AUROC and precision/recall at k = number planted, for UBM-base LR vs best HAND.
- **(b) T2 setting:** in each held-out dataset, 2 of 12 recordings get a wrong manufacturer label, with the same scoring.

## Predicted numbers (written before running)

| target | prediction |
|---|---|
| T1 | HAND-QC (best) 0.92, UBM-base 0.90, PERM-base 0.80, UBM+HAND 0.93 |
| T2 (chance 0.25) | best HAND 0.40, UBM-base 0.35, PERM-base 0.30, UBM+HAND 0.40; Δ1 ≈ −0.05, Δ2 ≈ 0.00 |
| T3 (chance 0.5) | HAND 0.60, UBM-base 0.55 |
| T4 (chance 0.33) | about 0.40 for all |
| K4 | T2 with datasets seen ≈ 0.95 for all arms, so a memorisation gap of about 0.5-0.6 |

**Predicted verdict: NULL.** UBM recognises datasets it has seen but does not generalise "manufacturer" to unseen datasets better than QC features.

## Compute and ethics

- CPU only, 4 threads; the run checkpoints each recording and can be resumed.
- Weights are CC BY-NC 4.0, so this is non-commercial research only.
- There are no clinical claims. From ds002778, only the healthy controls are used.
- Raw files are deleted after the 180-s segment is extracted; only derived features are kept.
