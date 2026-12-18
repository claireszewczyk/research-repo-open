# Pre-registration: W2 #70 "Does a brain model think chaos is a seizure?"

Written 2026-12-16, before any iEEG signal file (.eeg/.edf) was downloaded. What had been touched before hashing: S3 key listings for ds003029 and ds004100, their events.tsv / ieeg.json / channels.tsv sidecars, and ds003029/sourcedata/clinical_data_summary.xlsx (to parse seizure-onset-zone contacts). No signal value from either dataset has been read. A 3-channel random-noise check of the UBM processor was run (results in section 9).

## 0. Question in one line

Feed synthetic signals (Lorenz, Rössler, logistic map, digits of pi, a PRNG, pink noise, and spectrum-matched surrogates of each) through frozen UBM-small (EEG layer). With a seizure-vs-non-seizure probe trained on real human iEEG, do the low-dimensional chaotic signals score as "seizure" more than their phase-randomised twins, and more than handcrafted features (HAND) predict? If chaos and its surrogate score the same, UBM is reading spectra.

## 1. What two hostile reviewers insist on, folded in

**Skeptic of foundation-model transfer claims.**
- "Synthetic signals are out of distribution. Any probe extrapolates arbitrarily there; a 'seizure score' on Lorenz is meaningless unless you show it is specific to the seizure direction." -> Shuffled-label null (200 probes trained on within-patient-shuffled labels) applied to the same synthetic contrasts. Supported only if the seizure-trained probe beats that null.
- "Show the probe actually knows seizures first." -> Gate S1: held-out-patient AUC >= 0.70 on ds003029, then zero-shot to ds004100 (different centre, SEEG not ECoG).
- "Scrambled weights may do the same." -> PERM (3 seeds of the round-1 scrambled-weight encoder) everywhere, next to UBM.
- "Handcrafted features already capture determinism." -> HAND is a strong expert set including permutation entropy, autocorrelation decay and time-reversal asymmetry, which are themselves sensitive to phase structure. Primary test that UBM beats HAND (H1 real data) and that UBM's chaos signal survives regressing out HAND (H5).

**Artifact-hunting signal engineer.**
- "The processor rescales per recording and clips. A 64-s Lorenz recording and a 3-minute ictal run are scaled differently." -> Every surrogate is made **after** the processor, on the exact 8-s, 200 Hz input `x` the encoder sees, so original and surrogate share scaling, clipping, notch and low-pass. HAND is computed on the same `x`.
- "Plain phase randomisation makes a Gaussian. The logistic map and pi digits are not Gaussian, so 'orig vs surrogate' would test amplitude distribution, not dynamics." -> Primary surrogate is IAAFT (keeps amplitude spectrum **and** amplitude distribution). FT (Gaussian) and shuffle (keeps distribution, destroys spectrum) surrogates are secondary.
- "The time scale you choose for Lorenz decides its spectrum, so the ranking is a free parameter." -> Pre-registered 4-level speed sweep; a result must hold in >= 3 of 4 levels.
- "Pi and a PRNG are both i.i.d. digits; if the model separates them, your pipeline has an artefact." -> Negative control K5 (digits 0-9 from PCG64 vs pi, same marginal distribution).
- "Edge effects of per-window surrogates." -> Same per-window IAAFT applied to real ictal windows (H2), so the real-data comparison carries the same artefact.
- "iEEG channel positions don't exist in UBM's 10-20 world." -> Every input (real and synthetic) is embedded one channel at a time at a fixed T7 position. Position sensitivity (Cz) is an exploratory check.

## 2. Boring twins and how each is ruled out

| # | Boring twin | How it is ruled out (or not) |
|---|---|---|
| T1 | **Spectrum.** Chaos lands near seizures because of its power spectrum (rhythmic, peaky, steep) | IAAFT surrogate of every window has the identical amplitude spectrum and amplitude distribution. Δ(orig − IAAFT) isolates phase/nonlinear structure (H3). Real ictal windows get the same treatment (H2). |
| T2 | **Determinism features.** Autocorrelation decay and permutation entropy already explain the placement | HAND includes both (plus line length, Hjorth, band powers, 1/f slope, time-reversal asymmetry, spectral entropy). H5: residual of UBM score after a cross-validated HAND->UBM regression. |
| T3 | **Amplitude distribution** (logistic map is U-shaped, digits are uniform) | IAAFT keeps the distribution; FT vs IAAFT contrast reported (K2). |
| T4 | **Any readout separates chaos from surrogates**, not the seizure direction | 200 shuffled-label probes (H3 null). |
| T5 | **Architecture/preprocessing, not learning** | PERM encoder Δ (H3b). |
| T6 | **Time-scale choice** | 4-level speed sweep, >= 3/4 levels (K3). |
| T7 | **Probe doesn't know seizures, or knows only one centre** | S1 gate; leave-one-centre-out (K6); second dataset ds004100. |
| T8 | **Per-recording scaling leaks** (seizure runs scaled with the seizure inside) | Shared by UBM and HAND (both on the same `x`); ds004100 uses separately-recorded interictal runs. Not fully removable; flagged. |

## 3. Data (checked reachable and labelled before hashing)

**Primary: OpenNeuro ds003029** (CC0, "Fragility multi-center", NIH/JHH/UMMC/UMF, ECoG+SEEG). From S3 sidecars: 107 ictal runs from 36 subject folders, 99 with a parseable onset marker, 76 with an offset marker. Seizure-onset-zone (SOZ) contacts come from `sourcedata/clinical_data_summary.xlsx` (`soz_contacts`), matched to channel names: 33 subjects match (jh106, jh107, ummc001, ummc007 have none and are excluded). `sub-pt01` and `sub-pt1` are the same patient key (`pt1`) and are grouped together for every holdout.
- Onset marker: first event matching `sz event|eeg sz|onset|sz` (not offset). Offset: first later event matching `offset|end|eeg off`. Implemented in `code/survey.py`, output `results/label_survey.tsv`.
- Seizure windows: 8-s windows starting at onset, step 4 s, ending by min(offset, onset+60 s); if no offset, by onset+30 s.
- Non-seizure windows: pre-ictal baseline in the same run, starts 0 ... onset−23 s (window ends >= 15 s before onset), step 4 s. (ds003029 has essentially no separate interictal runs: 1 run.)
- Channels: good-status SOZ channels, capped at 10 per run (seeded choice if more).

**Second: OpenNeuro ds004100** (HUP, Penn, SEEG/ECoG, a different centre). 58 subjects, 213 ictal runs all with `sz onset`/`sz offset`, 113 separate interictal runs (57 subjects). SOZ from `channels.tsv` `status_description` containing `soz` (57 subjects).
- Up to the first 3 ictal runs and 2 interictal runs per patient.
- Seizure windows as above (onset to min(offset, onset+60)).
- Non-seizure windows: interictal runs, starts every 16 s, cap 18 per run.

Every recording is passed whole (selected channels only) through `universal_brain.load_processor("small", device="eeg")`, windows cut by `starts`, and each channel embedded alone at the T7 position (mean-pooled 384-d tokens). If a file fails to download or parse it is logged and skipped.

## 4. Synthetic signals (code/synth.py; seeds fixed)

Each "recording" = 64 s at 200 Hz (12,800 samples) -> 8 non-overlapping 8-s windows, 20 seeds per signal per speed level, 4 speed levels.

| Signal | Generator | Speed levels 1-4 |
|---|---|---|
| lorenz | x of Lorenz (10, 28, 8/3), RK4, random IC, 50 time-unit transient | spectral peak placed at 2, 4, 8, 16 Hz |
| rossler | x of Rössler (0.2, 0.2, 5.7), RK4 | peak at 2, 4, 8, 16 Hz |
| logistic | r = 3.9, random x0, 1000-iterate transient | 25, 50, 100, 200 iterates/s (linear interpolation) |
| pi | decimal digits 0-9 of pi, consecutive non-overlapping segments | 25, 50, 100, 200 digits/s |
| prng | PCG64 integers 0-9 | 25, 50, 100, 200 /s |
| pink | Gaussian 1/f (β = 1) | no time scale; 4 independent sets |

Controls made from every window of every signal, after the processor, on the 1600-sample `x`:
- **IAAFT** surrogate (primary; 100 iterations; keeps amplitude spectrum and distribution).
- FT surrogate (random phases, Gaussian) and shuffle surrogate (secondary).
- **Slope-matched noise**: Gaussian power-law noise with the 1/f slope (2-40 Hz log-log fit) of each original window, rescaled to the same SD ("matched for 1/f slope against pink noise").
- Exploratory: time-reversed originals; same windows at Cz position; a periodic reference (sin + 0.3·sin 2f at the flow peak frequency).

## 5. Encoders and features

- **UBM**: UBM-small EEG encoder, frozen. Mean over the 16 time tokens -> 384-d.
- **PERM**: same architecture with every parameter tensor's entries permuted (round-1 `permuted()`), seeds 0, 1, 2. Reported as mean and max.
- **HAND** (computed on the same `x`, per channel-window, ~33 features): log line length; Hjorth activity, mobility, complexity; autocorrelation 1/e decay lag, first zero crossing, ACF at 10/25/50/100 ms; permutation entropy (m = 3, 4, 5 at τ = 1; m = 4 at τ = 2, 4); relative log band power delta, theta, alpha, beta, low gamma (30-50), high gamma (50-90) and log total power; 1/f slope and offset (2-40 Hz); 90% spectral edge; spectral entropy; skewness; kurtosis; zero-crossing rate; time-reversal asymmetry (τ = 1, 5); max |x| / IQR.
- **UBM+HAND**: concatenation.

**Probe**: StandardScaler + logistic regression (balanced class weights), C chosen from {1e-3 ... 100} by inner GroupKFold over patients. Trained on channel-windows. Real-data window score = mean P(seizure) over the window's channels. Synthetic score = logit P(seizure) of the single-channel window, averaged over a seed's 8 windows.

## 6. Hypotheses and tests

Unit for synthetic tests: a (signal, speed level, seed) recording; orig and its surrogate are paired. "Chaotic family" = {lorenz, rossler, logistic}.

**Gate S1** (not in Holm family): ds003029 held-out-patient AUC (5-fold GroupKFold by patient key) of the UBM probe >= 0.70. If it fails, synthetic results are reported but the verdict cannot be better than NULL.

Primary family on ds003029 (Holm, α = 0.05, one-sided):
- **H1 (UBM beats HAND, real)**: held-out AUC(UBM) − AUC(HAND) > 0, patient-cluster bootstrap (2,000). Also reported: UBM+HAND vs HAND, UBM vs PERM.
- **H2 (beyond spectrum on real seizures)**: on held-out ictal channel-windows, UBM probe logit(orig) > logit(IAAFT of the same window); patient-level mean Δ, one-sided Wilcoxon over patients. Also reported: retention = AUC(surrogate ictal vs interictal) / AUC(orig ictal vs interictal) for UBM, PERM, HAND.
- **H3 (the idea: chaos > its own surrogate)**: chaotic family Δ = logit(orig) − logit(IAAFT) > 0, one-sided Wilcoxon over the 240 recordings, probe trained on all ds003029 patients. H3 additionally requires the shuffled-label null (200 probes) p < 0.05 for mean Δ; the reported p is the larger of the two.
- **H3b (learned, not architecture)**: Δ_UBM − Δ_PERM > 0 (PERM = mean of 3 seeds), paired by recording, one-sided Wilcoxon.
- **H5 (beyond HAND)**: ridge HAND -> UBM logit, fit with out-of-fold predictions (5 folds grouped by seed, all synthetic windows incl. surrogates and noise); residual Δ(orig − IAAFT) > 0 for the chaotic family, one-sided Wilcoxon.

Secondary / descriptive (no Holm, reported in full):
- **H4 rank ordering**: mean UBM seizure logit per original signal, pooled over levels; Kendall τ against the predicted order (section 8), and chaotic-family vs {pi, prng, pink} Mann-Whitney over recordings. Same under PERM and HAND. "Nearest seizure" also as kNN (k = 25, cosine, standardised embeddings) fraction of seizure windows among real neighbours.
- Δ per signal and per level, FT and shuffle surrogates, slope-matched noise vs original.

**Second dataset (ds004100)**, confirmatory only for tests that pass on ds003029, one-sided p < 0.05, no Holm:
- S1': zero-shot AUC of the ds003029 probe on ds004100, and within-ds004100 held-out-patient AUC.
- H1', H2' on ds004100 (within-ds004100 probes).
- H3' : synthetic Δ with a probe trained on all ds004100 patients.

## 7. Kill tests and thresholds

| ID | Kill test | Kills the claim if |
|---|---|---|
| K1 | Real ictal IAAFT (= H2) | retention >= 0.95 for UBM: the probe reads spectra on real seizures, so a synthetic Δ cannot be "seizure knowledge" |
| K2 | Surrogate type: FT vs IAAFT | chaotic Δ exists for FT but not IAAFT (distribution, not dynamics) |
| K3 | Speed sweep | chaotic Δ > 0 in fewer than 3 of 4 levels |
| K4 | PERM (= H3b) | PERM Δ >= UBM Δ |
| K5 | pi vs prng negative control | two-sided p < 0.05 for a pi − prng logit difference under UBM (artefact alarm) |
| K6 | Leave-one-centre-out (NIH, JHH, UMMC, UMF) | AUC < 0.65 on 2 or more centres |
| K7 | Shuffled-label null (= part of H3) | null p >= 0.05 |
| K8 | Time reversal (exploratory) | none; reported |
| K9 | Cz position (exploratory) | chaotic Δ changes sign at Cz: flagged as position-fragile |

Shuffled-label null: 200 reps, labels permuted within patient, probe refit with the C chosen on the real fit; gives null distributions for H3 mean Δ, for the H4 chaotic-minus-other gap, and (from one 5-fold pass per rep) for S1 AUC.

**Verdict rules**
- STRONG: S1 passes; H3, H3b and H5 pass after Holm; K1-K5 don't kill; H3' replicates on ds004100.
- WEAK: H3 passes after Holm but one of H3b, H5 or H3' fails, with no kill.
- NULL: H3 fails, or S1 fails.
- KILLED: H3 passes but a kill test (K1-K5) fires.
- BLOCKED: a dataset is unusable.

## 8. Predictions (written before data)

- S1 ds003029: UBM 0.82, HAND 0.86, PERM 0.76, UBM+HAND 0.87. H1 fails (HAND >= UBM).
- ds004100 zero-shot: UBM 0.72, HAND 0.75.
- H2: UBM AUC(orig vs IAAFT ictal) ≈ 0.58; retention ≈ 0.85 (some phase information, mostly spectrum). HAND retention ≈ 0.80.
- H3: chaotic Δ ≈ +0.3 logit, Wilcoxon p < 0.05, but shuffled-label null p ≈ 0.2 and PERM Δ ≈ +0.2 -> H3 fails or H3b fails. H5 residual Δ ≈ 0.
- Predicted UBM rank (most seizure-like first): lorenz > rossler > logistic > pink > prng ≈ pi. HAND and PERM: rossler > lorenz > pink > logistic > prng ≈ pi.
- K5: pi ≈ prng (no alarm).
- **Predicted verdict: NULL** (the model reads mostly spectrum; whatever phase signal exists is not seizure-specific).

## 9. Processor facts checked on synthetic noise before hashing

- Each channel is processed independently (a channel's `x` is identical alone or with others).
- Output is amplitude-invariant (×0.1, ×1, ×10 give the same `x`), but scaling depends on the whole recording passed in (per-channel, per-recording robust scaling). Hence surrogates are made after the processor.
- Throughput ≈ 256 single-channel 8-s windows per second on 4 CPUs.

## 10. Rules

Public, consented, de-identified data only; no re-identification, no medical/diagnostic claims (seizure detection here is a probe of the model, not a clinical tool). CC BY-NC weights, non-commercial. CPU only. Any deviation is logged in docs/deviations.md before results are seen.
