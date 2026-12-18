# R3-12 broadband retest: pre-registration

Written 2026-12-16, about 13:45 UTC, before any waveform file (waveform_h5/*.h5) from AI4EPS/quakeflow_nc or quakeflow_sc was downloaded in this session. Its SHA-256 goes in docs/00_hashes.txt and is committed (local git) and uploaded to Drive before the first waveform download. Every later change goes in docs/05_deviations.md with a timestamp, before the results it could affect are read.

## Disclosure: this is a follow-up, and the hypothesis came from looking at data

- This run follows R3-12 ("earthquake early warning", same Drive folder). R3-12 was pre-registered, ran, and came out NULL by its own size bar: frozen UBM features added 0.038 magnitude units (95% CI 0.036-0.040) over tau_c/Pd/SNR/distance/depth on held-out NC stations and days.
- **The hypothesis tested here was formed after seeing R3-12's results.** In particular, the M >= 3 gain (+0.072, CI 0.061-0.083) was one of R3-12's stratified secondary numbers, not its primary. Choosing to follow up the best-looking subgroup is a forking path. This run is the confirmatory test of that subgroup on new data, and should be read that way: a pass here counts; a pass in R3-12 alone would not.
- R3-12 also found that its training data was short-period (EH/EL, Md) while SC was broadband (HH/BH, ML), that NC-broadband training (2005-06, 1,609 traces) erased the gain, and that UBM-only features predict log SNR with R^2 = 0.96. These findings shaped the design below (broadband only, larger training set, amplitude-ratio HAND).
- Before writing this file, I downloaded the two networks' **metadata only** (events.csv, picks.csv) and counted, per year, HH traces passing the inclusion rules below and how many of them have catalogue M >= 3, by magnitude type. No waveform, no feature and no model output has been seen. The counts were used only to choose years and to fix the magnitude-type rule. They are in docs/year_selection.md.
- No code has touched any waveform from these years. A synthetic random-noise file was used to time the encoder (about 40 ms per trace for all feature sets on 4 CPUs).

## Question

Does the M >= 3 gain survive when training and testing use a single instrument type (broadband HH velocity only), with enough data, in two independent networks, against a HAND baseline strong enough to include the amplitude ratios that UBM's robust scaling might be picking up?

## Data

Source: Hugging Face AI4EPS/quakeflow_nc and AI4EPS/quakeflow_sc (MIT). Per-year HDF5, 100 Hz, 3 components, P/S picks, catalogue magnitudes. Streamed one year at a time; each file is deleted after windowing. Cite NCEDC (doi:10.7932/NCEDC), SCEDC (doi:10.7909/C3WD3xH1) and PhaseNet as the cards ask.

Chosen years (sizes from the Hugging Face API; counts from metadata, after inclusion rules 1-5 below, before rules 6-7):

| Network | Year files | GB | HH traces | of which M >= 3 |
|---|---|---|---|---|
| NC (primary) | 2010, 2011, 2014, 2021 | 33.1 | 51,563 | 1,634 (L 830, W 716, D 86, other 2) |
| SC (second, independent) | 2009, 2011 | 18.5 | 64,361 | 4,083 (ML only) |
| Total | | 51.6 | 115,924 | |

This is 32x (NC) and 40x (SC) R3-12's broadband training set of 1,609 traces, within the ~60 GB budget. If a download is blocked or throttled to unusable speed, the remaining years are listed, not replaced silently; a replacement year can only be added through a deviation entry written before its waveforms are read.

## Inclusion (one trace = one event x one HH station)

1. Instrument HH (broadband velocity), unit 1e-6 m/s. Nothing else (no BH, EH, EL, HN).
2. A P pick exists (first P used).
3. At least 5 s before P and 3 s after P inside the trace.
4. Z-component snr (dataset attribute) >= 2.
5. Epicentral distance <= 150 km.
6. All three components finite and not all-zero in the window.
7. Magnitude type. SC: ML ('l') only, held fixed. NC: the catalogue uses Md ('D') for small events and ML ('L') / Mw ('W') for larger ones, so fixing one type would remove almost all M >= 3 events (fixing D leaves 86 M >= 3 traces). NC therefore keeps types D, L and W, and **carries magnitude type as a covariate** (two indicator columns, L and W) in every NC model, HAND and UBM alike. Other NC types are dropped. Caveat, stated now: the type indicator is catalogue information, not real-time information, and it is correlated with size; it helps HAND and UBM+HAND equally but leaves less room for any gain. Sensitivity analyses: NC without the type indicators, and NC ML-only (L).
8. CPU cap: at most 60,000 traces per network in the analysis, by event (keep an event if crc32(event_id)/2^32 is below a fraction set from trace counts only). Expected to bind only lightly (SC ~64k).

## Window and encoder input (unchanged from R3-12)

- Window P-5 s to P+3 s (800 samples). Nothing after P+3 s is read by any feature.
- Each component demeaned, 100 -> 200 Hz (resample_poly 2/1), mirror-padded 16 s each side using only window samples, divided by its median absolute deviation (x 1e-5), then the official `load_processor("small", device="eeg")` and an 8-s window at 16 s.
- Encoder `load_encoder("small", device="eeg")`, frozen; feature = mean over tokens (384).
- **Primary input: Z only at Cz** (as in R3-12's primary, where the M >= 3 gain was found). Secondary: E, N, Z at C3, C4, Cz.
- PERM encoder: every weight tensor permuted within itself, seed 7.

## Features and models

All ridge regression on standardised features; alpha by inner GroupKFold(3) by station over 10^[-2..5] (15 values), as in R3-12. Target: catalogue magnitude.

- **HAND_BASE** (strong standard set): log10 tau_c; log10 Pd (Z velocity -> integrate -> 4th-order zero-phase Butterworth high-pass 0.075 Hz over the 8-s window -> max |u| over P..P+3 s); log10 peak |v| (Z, P..P+3 s); log10 peak 3-component displacement (vector norm of the same high-passed displacement, P..P+3 s); log10 snr; log10 distance; depth. tau_c = 2 pi / sqrt(sum v^2 / sum u^2) over P..P+3 s with the same high-pass on v.
- **HAND_RATIO** (amplitude-ratio and spectral-shape features that could mimic what UBM gets after robust scaling), all from Z, P..P+3 s unless stated:
  - band-power ratios (Welch, nperseg 128): log(P[3-8]/P[1-3]), log(P[8-20]/P[3-8]), log(P[8-20]/P[1-3]);
  - band-wise signal-to-noise: log(P..P+3 s band power / P-5..P-0.5 s band power) for 1-3, 3-8 and 8-20 Hz;
  - frequency-weighted average frequency (0.5-25 Hz) of the velocity PSD and of the displacement PSD;
  - log tau_p max: Allen-Kanamori recursive predominant period (alpha 0.99, started at P-5 s), maximum over P+0.1..P+3 s;
  - log growth: log(peak |v| in P+2..P+3 s / peak |v| in P..P+1 s);
  - log peak-over-MAD: log(peak |v| in P..P+3 s / MAD of the 8-s Z window), i.e. the peak as the robust scaler sees it.
- **HAND_FULL** = HAND_BASE + HAND_RATIO.
- Models: (a) HAND_BASE; (c) UBM + HAND_BASE; (a') HAND_FULL; (c') UBM + HAND_FULL; (b) UBM + log distance; PERM-(c) = PERM + HAND_BASE; PERM-(b). NC models also carry the two magnitude-type indicators.

## Splits

Within each network separately: R3-12's 5 x 5 station x day grid (stations into 5 GroupKFold folds; UTC event days randomly into 5 folds, seed 0). Test cell (i, j) is predicted by a model trained on station fold != i AND day fold != j. Every trace is predicted once, from a model that saw neither its station nor its day.

Transfer (K5): fit on all of NC (alpha by inner station CV), predict SC. SC traces get the NC 'L' type indicator (both are local magnitudes). Sensitivity: fit on NC ML-only.

## Metrics and uncertainty

- delta-MAE = MAE(reference) - MAE(new); positive means the new model is better. Trace level, on cross-validated predictions.
- **M >= 3 subset** = traces whose catalogue magnitude is >= 3, predicted by models trained on all magnitudes (as in R3-12's K5).
- 95% CI: cluster bootstrap over events, 2,000 reps.
- Also reported: R^2, AUC for M >= 3, event-level MAE (mean prediction over an event's stations).

## Hypotheses

- **H1 (primary, decides the verdict):** for M >= 3, delta-MAE (a minus c) >= 0.05 with the 95% CI excluding 0, in NC-broadband AND in SC-broadband, each tested separately.
- **H2 (reported, not the decider):** the same delta at all magnitudes, each network.

## Controls

- PERM (weights permuted within each tensor, seed 7).
- Shuffled null: 200 reps; event magnitudes permuted across events within year file (an event's traces share one permuted label); models (a) and (c) refit on the same folds with alpha fixed per fold at the real-label value. Reported: null distribution of the M >= 3 delta-MAE (a - c) and the rank p of the real value (floor 1/201).
- Station x day grouped CV (above).
- SNR-matched bins: tertiles of log snr within each network; models (a) and (c) refit from scratch within each tertile with the same grid CV.
- Distance terciles: delta reported per tercile (all magnitudes and M >= 3).

## Kill tests

- **K1:** in either network, the M >= 3 delta-MAE (a - c) is < 0.05 or its CI includes 0 -> **NULL**.
- **K2 (amplitude proxy):** in either network, the M >= 3 delta-MAE (a' - c'), i.e. UBM's gain once HAND has the ratio features, has its CI including 0 or a point estimate < 0.025 (half the bar) -> **KILLED** as an amplitude proxy.
- **K3 (SNR):** in either network, the M >= 3 delta-MAE computed from the three within-tertile refits (predictions pooled across tertiles) has its CI including 0 or a point estimate < 0.025 -> **KILLED**. Per-tertile values are reported too.
- **K4 (PERM):** in either network, MAE(PERM-c) - MAE(c) on M >= 3 has a CI including 0 -> **NULL** (scrambled weights do as well).
- **K5 (transfer):** NC-trained, SC-tested M >= 3 delta-MAE (a - c) has its CI including 0 or is negative -> reported as **non-transferring; verdict at most WEAK**.

## Verdict rule

- **NULL** if K1 or K4.
- **KILLED** if H1 passes but K2 or K3 triggers.
- **STRONG** if H1 passes, K2-K5 do not trigger, and the M >= 3 gain over HAND_FULL (a' - c') is itself >= 0.05 with CI excluding 0 in both networks.
- **WEAK** if H1 passes and nothing kills it, but the gain over HAND_FULL is between 0.025 and 0.05 in either network, or K5 triggers.
- Order of checks: K1, K4, K2, K3, then K5.

## Secondary (reported, not part of the verdict)

- 3-component input (C3/C4/Cz) for (a) vs (c).
- NC sensitivity: no type indicators; ML-only.
- UBM-only -> log snr R^2 (CV), as in R3-12; also UBM-only -> each HAND_RATIO feature.
- Delta-MAE by magnitude bin (M < 1, 1-2, 2-3, 3-4, >= 4) for figures.

## My predictions, written before any waveform is read

I expect R3-12's M >= 3 gain to shrink a lot on single-instrument broadband data, as its small NC-broadband check suggested.

| Quantity | NC broadband | SC broadband |
|---|---|---|
| MAE (a) HAND_BASE, all M | 0.24 | 0.22 |
| H2: delta (a - c), all M | +0.015 [CI excludes 0] | +0.010 [CI excludes 0] |
| H1: delta (a - c), M >= 3 | +0.02 [CI may include 0] | +0.015 |
| K2: delta (a' - c'), M >= 3 | +0.005 | +0.005 |
| K4: PERM-c minus c, M >= 3 | +0.01 | +0.01 |
| K5: NC -> SC delta (a - c), M >= 3 | ~0 | - |
| UBM-only -> log snr R^2 | 0.95 | 0.95 |

Predicted verdict: **NULL** (H1 fails on size in at least one network), with probability about 0.75; KILLED about 0.15; WEAK or STRONG about 0.10.

## Time box

Freeze analysis by 22:00 UTC 2026-12-16 with whatever years are windowed by then; unfinished years are listed.

## Limits

Non-commercial research only (UBM weights CC BY-NC 4.0). No operational early-warning claim is made from any result. CPU only.
