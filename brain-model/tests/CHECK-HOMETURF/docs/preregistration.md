# CHECK home-turf scorecard: pre-registration

Written 2026-12-16, before any EEG signal was read and before any embedding or feature was computed. At this point only S3 listings, dataset_description/participants/README/events/channels sidecars were inspected to verify labels. The SHA-256 of this file goes in docs/00_hashes.txt before the first build runs.

## Question

On ordinary, labelled human EEG tasks that UBM was built for, how much does frozen UBM-small (standard project setup: `load_encoder("small", device="eeg")`, `load_processor` preprocessing, token-mean pooling, linear/logistic probe) beat strong handcrafted features (HAND)? That gap caps what any "weird transfer" test can show.

## Tasks, data, holdout (all verified on s3.amazonaws.com/openneuro.org)

| # | Task | Dataset | Label (verified) | Units / holdout | Window | Channels | Metric |
|---|---|---|---|---|---|---|---|
| T1 | Sleep staging, 5 class (W, N1, N2, N3, REM) | ds005555 BOAS, acq-psg | `stage_hum` in *_acq-psg_events.tsv (majority of 3 human scorers; README: 0 W, 1 N1, 2 N2, 3 N3, 4 REM, 8 disconnection -> dropped) | 40 people: one night per distinct `pid` (participants.tsv has repeat nights of the same person under different sub ids, so grouping is by pid), random seed 0; GroupKFold(5) by person | middle 16 s of each 30-s epoch, as 2 x 8 s (features averaged) ; up to 40 epochs per stage per person (seed 0) | F3 F4 C3 C4 O1 O2 | Cohen's kappa (pooled out-of-fold) |
| T2 | Seizure vs interictal (research framing only) | ds003029 (iEEG, 4 centres) | ictal: 8-s windows between the first seizure-onset and offset marker in task-ictal runs' events.tsv; interictal: task-interictal runs | patients having both classes; GroupKFold(5) by patient | 8 s, non-overlapping; interictal up to 30 per run evenly spaced | 8 good ECoG/SEEG channels per run, evenly spaced through the channel list; each channel embedded alone at a fixed position (T7, as in W2 #70), features averaged over channels | window AUC |
| T3 | Eyes open vs eyes closed rest | ds004148, session 1 | task-eyesopen vs task-eyesclosed files | 60 subjects, GroupKFold(5) by subject | 20 non-overlapping 8 s per file (skip first 8 s) | 19 10-20 (Fp1 Fp2 F7 F3 Fz F4 F8 T7 C3 Cz C4 T8 P7 P3 Pz P4 P8 O1 O2) | window AUC |
| T4 | Motor imagery left vs right fist | ds004362 (EEG Motor Movement/Imagery, BCI2000) | runs 4, 8, 12: TASK2T1 = imagined left fist, TASK2T2 = imagined right fist (README) | 105 subjects (088, 092, 100, 104 excluded in advance: known wrong sampling/timing in this dataset); GroupKFold(5) by subject, i.e. cross-subject | 0-4 s after cue | 21 sensorimotor (FC5 FC3 FC1 FCz FC2 FC4 FC6 C5 C3 C1 Cz C2 C4 C6 CP5 CP3 CP1 CPz CP2 CP4 CP6) | trial AUC |
| T5 | Age regression from resting EEG | ds005385 (Dortmund lifespan), ses-1 EyesClosed acq-pre | `age` in participants.tsv (20-70+) | 300 random subjects (seed 0); 5-fold CV by subject (one row per subject) | 10 non-overlapping 8 s (skip first 8 s), features averaged per subject | 19 10-20 | MAE in years (also R^2) |
| T6 | Auditory oddball P300: target vs standard | ds003061 | events `value`: oddball / oddball_with_reponse vs standard (noise distractors dropped) | 13 subjects, leave-one-subject-out | -0.2 to 0.8 s around tone onset (1 s) | 19 10-20 | trial AUC |

Standards per run in T6 are subsampled to 2x the targets (seed 0) for compute; T1 uses class-capped sampling (so kappa is on the sampled set, not natural prevalence).

Pretraining overlap, noted in advance: the UBM EEG pretraining corpus (configs/eeg.yaml) lists Schalk2004Bci2000 (= ds004362, T4) and other MI, P300 and sleep datasets. ds005555, ds003029, ds004148, ds005385 and ds003061 are not named. If anything, T4 overlap favours UBM (self-supervised exposure to the test subjects' signals).

## Feature sets and models

All signals: MNE read, channels picked and renamed to 10-20 names where needed, resampled to 200 Hz.

- **UBM**: the official processor output (200 Hz, notch, robust per-window scaling) -> frozen encoder "small" -> mean over all tokens (channels x 0.5-s patches) -> 384-d per window. T1 averages its 2 chunks; T2 averages its 8 single-channel embeddings; T5 averages its 10 windows per subject.
- **PERM**: identical, encoder with every parameter tensor's entries permuted (seed 0; one seed, see deviations if more are run).
- **HAND** (computed on the µV signal after 0.5 Hz high-pass and 50/60 Hz notch, resampled to 200 Hz; i.e. what a lab would use, keeping absolute amplitude):
  - per channel: log absolute power and relative power in delta 1-4, theta 4-8, alpha 8-13, sigma 11-16, beta 13-30, gamma 30-45 Hz (Welch, 2-s segments); 1/f slope and offset (log-log fit 2-40 Hz); Hjorth activity (log), mobility, complexity; log line length; spectral entropy (1-45 Hz); SEF90; peak alpha frequency (centre of gravity 7-14 Hz); skewness; kurtosis.
  - inter-channel: magnitude-squared coherence per band (delta to gamma), averaged over all channel pairs, plus each left-right homologous pair available (F3-F4, C3-C4, P3-P4, O1-O2, F7-F8, T7-T8, P7-P8, FC3-FC4, CP3-CP4).
  - T2 (iEEG, 8 arbitrary channels): per-channel features aggregated by mean, SD and max over channels, plus all-pair mean coherence per band.
  - task-specific: T4 mu (8-13) and beta (13-30) ERD = log(power 0-4 s / power -2-0 s) at every channel, C3-C4 lateralisation of mu and beta ERD, plus filter-bank CSP (mu and beta, 3 filter pairs each, log-variance) fit inside each training fold only. T6 baseline-corrected (-0.2-0 s) mean amplitude in 50-ms bins from 0 to 0.8 s at all 19 channels (the standard BCI/ERP feature), plus N1 (80-150 ms), P2 (150-250), N2 (200-300), P3 (250-500) mean amplitudes and P3 peak amplitude and latency (250-600 ms) at Fz, Cz, Pz. T1 sigma power and delta/beta ratio are covered by the per-channel set. T5 peak alpha frequency covered.
- **Models** (all with standardisation, hyperparameters tuned by inner GroupKFold(3-5) on training subjects only):
  - UBM, PERM, HAND-lin, UBM+HAND: logistic regression (balanced classes; multinomial for T1) or ridge (T5), C/alpha grid 1e-3...1e2.
  - HAND-HGB: sklearn HistGradientBoostingClassifier/Regressor, grid learning_rate {0.05, 0.1} x max_leaf_nodes {15, 31} x l2_regularization {0, 1}, max_iter 300, early stopping on an internal 10% split; class_weight balanced.
  - **best-HAND** = whichever of HAND-lin and HAND-HGB has the better outer-CV score on that task. This selection is made on the test folds and slightly favours HAND; it is pre-registered as such (both are also reported).

## Analyses and tests

For each task: pooled out-of-fold predictions; subject-cluster bootstrap (2000 resamples of subjects/patients/people) for 95% CIs of every metric and every difference.

Confirmatory tests (18, Holm-corrected together, alpha 0.05):
- A_t: UBM vs best-HAND (two-sided bootstrap p), t = T1..T6.
- B_t: UBM > PERM (one-sided).
- C_t: UBM+HAND > best-HAND (one-sided): does UBM add anything on top?

Shuffled-label null for the UBM probe (100 reps, hyperparameters fixed at the most-chosen value; labels shuffled within subject for T1, T3, T4, T6, within patient for T2, across subjects for T5). Reported per task as p = (1 + #null >= observed)/(1 + 100).

Signs: all differences are reported so that positive = UBM better (for T5, Δ = MAE(best-HAND) - MAE(UBM)).

**Win / tie / loss rule** per task: a clear UBM win needs Holm-significant A_t, CI excluding 0, and Δ at least +0.02 AUC (T2, T3, T4, T6), +0.03 kappa (T1), or 0.5 years MAE (T5). A clear loss is the same in the other direction. Otherwise tie.

Secondary (exploratory, not in Holm): HAND-scaled (the per-channel HAND set computed on UBM's robust-scaled processor input, to see how much the gap is due to amplitude scaling); T4 HAND without the baseline-dependent ERD features; UBM-HGB.

## Predictions (written before any results)

| Task | UBM | best-HAND | Δ UBM − best-HAND | PERM | UBM+HAND − best-HAND |
|---|---|---|---|---|---|
| T1 sleep (kappa) | 0.66 | 0.70 (HGB) | −0.04 | 0.55 | +0.01 |
| T2 seizure (AUC) | 0.88 | 0.90 | −0.02 | 0.83 | +0.01 |
| T3 EO/EC (AUC) | 0.94 | 0.96 | −0.02 | 0.85 | +0.00 |
| T4 MI (AUC) | 0.55 | 0.65 | −0.10 | 0.52 | +0.00 |
| T5 age (MAE, y) | 9.5 | 8.5 | −1.0 y | 10.5 | +0.2 y |
| T6 P300 (AUC) | 0.78 | 0.88 | −0.10 | 0.70 | +0.00 |

Predicted pattern: UBM beats PERM on every task, but no clear UBM win anywhere; ties on spectral-state tasks (T1, T2, T3), clear losses where the signal is spatial (T4 lateralisation) or temporal (T6 ERP timing) or absolute-amplitude (T5), because token-mean pooling and robust per-window scaling throw those away. UBM adds at most ~0.01 on top of HAND. Predicted verdict: UBM's home advantage is about zero or negative with this setup, so transfer tests that HAND can address will mostly tie or lose.

## Rules

- Public, consented, de-identified data only; no diagnosis claims (T2 is window classification for research); age is a cohort-level regression, no individual claims. CC BY-NC weights, non-commercial. CPU only.
- Fallbacks if a dataset cannot be built (logged as deviations before results): T1 none; T2 -> ds004100; T3 -> ds005385 EO vs EC; T5 -> ds003775; T6 -> ds003490 controls.
- Every deviation is written to docs/deviations.md before results of the affected task are seen.
