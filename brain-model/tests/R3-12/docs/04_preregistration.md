# R3-12 pre-registration: UBM as an earthquake early-warning reader

Written 2026-12-16 03:35 UTC, before any waveform, events.csv or picks.csv from AI4EPS/quakeflow_nc or quakeflow_sc was downloaded in this session. File listing and sizes, and the round-2 feasibility pilot notes (feasibility.md section 6/10), are the only prior contact with the data. SHA-256 of this file goes in docs/00_hashes.txt and is committed before the first download. Any change after that is logged in docs/05_deviations.md with a timestamp, before results are read.

## Claim under test

From only P-5 s to P+3 s of a 3-component velocity record (nothing after P+3 s), frozen UBM small/eeg encoder features plus a ridge regressor predict the catalogue magnitude better than standard early-warning parameters (tau_c, Pd) with distance. Trained in Northern California (NC), tested on held-out NC stations and on Southern California (SC).

## Data

- NC: AI4EPS/quakeflow_nc `waveform_h5/{1993..2003}.h5` (19.3 GB in all) + `events.csv`. Streamed one year at a time, windowed, then deleted.
- SC: AI4EPS/quakeflow_sc `waveform_h5/{2004..2008}.h5` (10.4 GB) + `events.csv`. SC 2004-2007 are used first as a pipeline dry run; the dry run is used only to check that code runs and arrays are finite, not to look at any model metric.
- Licence MIT; cite NCEDC, SCEDC and PhaseNet/QuakeFlow as the dataset cards ask.

## Inclusion (per station trace = one event x one station)

1. Channel family HH (broadband velocity) only; HN (acceleration) never used.
   Contingency, fixed now: if NC 1993-2003 gives fewer than 2,000 included HH traces, short-period velocity channels (EH/HH both velocity) are added with an instrument-family indicator as a covariate in every model, and HH-only results are also reported.
2. A P pick exists in the trace's phase list (first P used).
3. At least 5 s of data before P, and at least 3 s after P inside the 120-s trace.
4. snr >= 2 on the Z component (dataset's `snr` attribute, Z entry; if snr is scalar, that value).
5. Epicentral distance <= 150 km.
6. Magnitude type: within each network, the single most common `magnitude_type` among included traces is kept (decided from counts only); other types dropped.
7. Finite samples, no all-zero component in the window.
8. Cap: if more than 40,000 NC traces pass, a random subsample of 40,000 traces (seed 0, sampled by event so all traces of a chosen event are kept) is used; SC cap 20,000 the same way. Caps exist only for CPU time.

## Windows and encoder input

- Window: P-5 s to P+3 s (800 samples at 100 Hz). Nothing after P+3 s is read by any feature.
- Component map, fixed: E -> C3, N -> C4, Z -> Cz (standard_1020 montage). Component order in the file is taken from its attributes; if absent, assumed E, N, Z.
- Each component: demean, upsample 100 -> 200 Hz (scipy resample_poly 2/1), mirror-pad 16 s each side using only window samples (so no post-P+3 data enters), rescale by median absolute deviation to EEG-like volts. Then the official `load_processor("small", device="eeg")` (0.1-75 Hz FIR, 50/60 Hz notch, robust scaler, clamp 20) and the window at 16 s, 8 s long.
- Encoder `load_encoder("small", device="eeg")`, frozen. Feature = mean over all tokens (384 dims).
- PERM encoder: every weight tensor permuted within itself, seed 7.

## Features and models (all ridge, standardised features, alpha chosen by nested CV over 10^[-2..5], inner GroupKFold(3) by station)

- HAND (a): log10 tau_c, log10 Pd, log10 peak |v| in P..P+3 s (Z), log10 snr, log10 distance, depth_km. Pd and tau_c from Z: velocity -> integrate to displacement -> 4th-order Butterworth high-pass 0.075 Hz (zero-phase, on the 8-s window) -> over P..P+3 s, r = sum(v^2)/sum(u^2), tau_c = 2*pi/sqrt(r), Pd = max |u|. If amplitude units differ between traces (e.g. counts vs m/s), the `unit` value enters as an indicator covariate in HAND.
- UBM (b): 384 UBM features + log10 distance.
- UBM+HAND (c): both.
- PERM (b): PERM features + log10 distance.

## Splits

- Within NC: 5-fold GroupKFold by station. Additionally, for each test fold, any training trace whose event day (UTC date of the origin) occurs among the test fold's event days is dropped from training. So test stations and test days are both unseen.
- Transfer: fit on all NC (alpha by inner CV), predict SC.

## Metrics

- Target: catalogue magnitude. MAE (primary), R^2, AUC for M >= 3 (continuous prediction as score), all at trace level. Event-level (mean prediction over an event's stations) reported as secondary.
- Uncertainty: cluster bootstrap over events, 2,000 reps, for delta-MAE = MAE(a) - MAE(c) (positive = UBM helps).

## Predictions

- P1: within NC, held-out stations: delta-MAE (a minus c) 95% CI excludes 0 and point estimate >= 0.05 magnitude units.
- P2: trained on NC only, (c) beats (a) on SC: delta-MAE 95% CI excludes 0 (positive).
- P3: (b) beats PERM (b) within NC: MAE(PERM b) - MAE(b) 95% CI excludes 0 (positive).

## Boring twins and checks

1. Amplitude: UBM must add on top of HAND (c vs a).
2. Distance: given to all models; results stratified by NC distance tercile.
3. Station/site: station-held-out CV, NC -> SC transfer.
4. SNR leak: CV R^2 of predicting log10 snr from UBM-only features (384) is reported. P1 repeated within NC snr tertiles, each refit from scratch with the same CV.
5. Aftershocks: day-blocked training exclusion (above).
6. Position (#13): models (b) and (c) rerun with (i) components permuted across positions (E->Cz, N->C3, Z->C4) and (ii) all three components at Cz. Implemented by permuting / replacing the channel_positions rows passed to the encoder while x is unchanged.

## Controls

- PERM encoder (seed 7).
- HAND.
- Shuffled null: magnitudes permuted across traces within year-file (event-wise: an event's traces keep one shared permuted label), 200 reps, model (c) refit with the same CV; for CPU, alpha is fixed per fold at the value chosen on the real labels. Reported: null distribution of MAE(c) and the real MAE's rank.

## Kill tests (premortem)

- K1: P1 delta-MAE CI includes 0 -> NULL ("brain features add nothing to tau_c/Pd").
- K2: in at least 2 of 3 snr tertiles (refit within tertile), delta-MAE CI includes 0 or is negative -> amplitude twin, KILLED.
- K3: position shuffle (i) or (ii) changes MAE of (b) by > 10% relative -> position artefact, reported (the verdict cannot be STRONG).
- K4: NC -> SC delta-MAE < 25% of within-NC delta-MAE -> does not transfer, at most WEAK.
- K5: delta-MAE CI excludes 0 (positive) for M < 2 but not for M >= 3 -> not useful for warning; M >= 3 subset reported separately in any case.
- K6 (#20, secondary, descriptive): shallow vs deep (depth below vs at/above NC median depth of included traces) AUC from ridge-logistic on HAND-noDepth (log tau_c, log Pd, log peak, log snr, log distance, plus spectral corner proxy log(power 5-15 Hz / power 0.5-3 Hz) and spectral slope over 1-20 Hz in P..P+3 s) vs the same + UBM; same station/day CV; bootstrap CI on delta-AUC.

## Verdict rule

- NULL: K1 (P1 fails).
- KILLED: P1 passes but K2 triggers.
- STRONG: P1, P2, P3 all pass and none of K2, K3, K4 triggers.
- WEAK: P1 passes and not KILLED, but something else fails (P2, P3, K3, K4, K5).
- K5 and K6 are reported, and K5 is noted in the verdict line.

## Time box

8 hours from 03:30 UTC; freeze analysis at hour 6 (09:30 UTC) with whatever NC years are windowed by then. Unfinished years are listed, not silently dropped.

## Limits

Non-commercial research (UBM weights CC BY-NC 4.0). No operational early-warning claim is made from any result.
