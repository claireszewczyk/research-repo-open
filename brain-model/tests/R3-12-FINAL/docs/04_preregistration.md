# R3-12 final confirmation: pre-registration

Written 2026-12-16, finished about 16:10 UTC, before any waveform file (waveform_h5/*.h5) for the years below was downloaded in this session. Its SHA-256, and the SHA-256 of every code file, go in docs/00_hashes.txt, which is uploaded to Drive before the first waveform download. Every later change goes in docs/05_deviations.md with a timestamp, before the results it could affect are read. No bar below moves after results are seen.

## What this run is

The last test of the one live thread in the UBM discovery project. R3-12 (NULL, +0.038 at all magnitudes, +0.072 at M >= 3 on short-period NC data) and the broadband retest (NULL: SC +0.094 at M >= 3, NC +0.044, NC weak in SNR-matched refits and in its ML-only subset) both point at a modest M >= 3 gain. This run reruns the retest's frozen pipeline on years neither earlier run touched, with one change of emphasis: the deciding test is now the one where NC wobbled, the SNR-matched gain over the amplitude-ratio HAND set. It confirms or closes. No new features, models or ideas.

## Disclosure

- The hypothesis comes from looking at the two earlier runs' results. The primary test was chosen because it is the weakest point of the retest (NC SNR-matched M >= 3 gain over HAND_BASE was +0.016; the gain over HAND_FULL was not computed SNR-matched). This is a confirmatory test of that point on new data.
- Before writing this file I read both earlier runs' docs and code. I have seen no waveform, feature or model output from the years chosen below. Year choice uses only the retest's metadata table (docs/year_selection.md of the retest, counts from events.csv + picks.csv) and Hugging Face file sizes (API listing, re-checked 16:00 UTC today).

## Years already used (excluded)

| Run | NC | SC |
|---|---|---|
| R3-12 | 1993-2003 (short-period EH/EL, primary); 2005, 2006 (broadband HH/BH, transfer check, D6) | 2004-2007 (BH, dry run + test), 2008 (test) |
| Broadband retest | 2010, 2011, 2014, 2021 | 2009, 2011 |

Note: the task brief lists NC 2005-06 under the retest; per the docs they were R3-12's broadband check (R3-12 D6). Either way they are excluded.

## Fresh years chosen

Target: at least as many M >= 3 broadband traces per network as the retest analysed (NC 1,614; SC 3,910), within about 60 GB, one year file at a time, deleted after windowing.

| Network | Year files | GB | HH traces (metadata, rules 1-5) | M >= 3 (metadata) |
|---|---|---|---|---|
| NC | 2012, 2013, 2015, 2020 | 35.96 | 10,631 + 11,421 + 8,698 + 12,579 = 43,329 | 402 + 445 + 360 + 432 = 1,639 (types D/L/W only) |
| SC | 2010 | 17.82 | 66,349 | 7,654 (7,281 ML) |
| Total | | 53.78 | | |

- NC: the four candidate years (2012, 2013, 2015-2020) with the most M >= 3 HH traces per GB that together reach the retest's 1,614. 2013 (53/GB), 2020 (45), 2015 (42), 2012 (42); next would be 2016 (38), 2019 (37), 2017 (32), 2018 (25).
- SC: 2010 alone gives 7,281 ML M >= 3 traces, 1.9x the retest's 3,910, for 17.8 GB. The 60,000-trace CPU cap will bind (65,247 main-type traces), cutting by the same label-blind event hash as the retest.
- **Contingency, fixed now:** if after selection (rules 1-8) NC has fewer than 1,614 M >= 3 traces, NC 2019 (8.61 GB, 319 M >= 3 in metadata; total 62.4 GB) is added through a deviation entry written before any NC model is fit, decided from trace counts only. If SC has fewer than 3,910, SC 2012 (12.86 GB) is added the same way. If a download is blocked, the year is listed, not silently replaced.
- Order of processing: NC 2013, NC 2020, SC 2010, NC 2012, NC 2015.

Source: Hugging Face AI4EPS/quakeflow_nc and AI4EPS/quakeflow_sc (MIT). Cite NCEDC (doi:10.7932/NCEDC), SCEDC (doi:10.7909/C3WD3xH1) and PhaseNet (Zhu & Beroza 2018).

## Frozen from the retest (unchanged)

The retest's docs/04_preregistration.md (SHA-256 ee86d2e2...ef75bb) defines all of these; its code is reused byte for byte except as listed in "Code changes" below.

- Inclusion rules 1-8: HH, unit 1e-6 m/s; P pick; >= 5 s before / 3 s after P in trace; Z snr >= 2; distance <= 150 km; three finite non-zero components; magnitude types SC ML ('l') only, NC D/L/W with two type indicators (L, W) in every NC model; 60,000-trace cap per network by crc32(event_id) hash.
- Window P-5 s..P+3 s; encoder preprocessing (demean, 100->200 Hz, 16-s mirror pad, MAD scaling x 1e-5, official `load_processor("small", device="eeg")`, 8-s window at 16 s); frozen `load_encoder("small", device="eeg")`, token mean, 384-d; primary input Z only at Cz; 3-component secondary as before. PERM: weights permuted within each tensor, seed 7.
- HAND_BASE (7 features) and HAND_RATIO (11 amplitude-ratio / spectral-shape features); HAND_FULL = both. Code: code/hand.py, unchanged.
- Models: a = HAND_BASE; c = UBM + HAND_BASE; a2 = HAND_FULL ("amplitude-ratio HAND"); c2 = UBM + HAND_FULL; b; pc = PERM + HAND_BASE; pb; pc2. All ridge on standardised features, alpha from 10^[-2..5] (15 values) by inner GroupKFold(3) by station.
- CV: 5 x 5 station x day grid per network (stations GroupKFold(5); UTC days to 5 folds, seed 0). Every trace predicted by a model that saw neither its station nor its day.
- SNR matching: tertiles of log snr within each network; every model refit from scratch inside each tertile with the same grid CV; predictions pooled across tertiles.
- Metrics: delta = MAE(reference) - MAE(new), positive = UBM helps; M >= 3 subset = catalogue M >= 3, models trained on all magnitudes; 95% CI by cluster bootstrap over events, 2,000 reps, seed 1.
- Shuffled null: 200 reps, event magnitudes permuted across events within year file (seed 42), alpha fixed per fold at the real-label value.
- Transfer NC -> SC: fit on all NC, predict SC with the NC 'L' indicator.

## Code changes (additions only; nothing frozen is altered)

code/analysis.py = retest analysis.py plus: (1) SNR-tertile refits of a2 and c2 as well as a and c; (2) SNR-matched delta by magnitude bin; (3) NC within-type refits for D, L and W (the retest did L only), for a - c and a2 - c2; (4) the shuffled null also scored for a2 - c2 (same permuted labels); (5) SC -> NC transfer (fit on all SC, no type indicators; predict NC with no type indicators); (6) the new verdict function. code/run_all.sh and run_year.sh differ only in the year list and root path. code/extract.py, hand.py, embed.py are byte-identical to the retest's. code/analysis_retest_original.py is the retest's file, kept for diffing.

## PRIMARY test (decides the verdict)

For each network separately (NC, SC): the pooled SNR-matched M >= 3 gain of UBM + HAND_FULL over HAND_FULL,

  delta_P = MAE(a2) - MAE(c2), on traces with catalogue M >= 3, using the SNR-tertile refit predictions,

**passes** if delta_P >= 0.05 magnitude units AND its bootstrap 95% CI lower bound > 0.

## Verdict rule (fixed now)

- **CONFIRMED**: PRIMARY passes in both NC and SC.
- **WEAK**: PRIMARY passes in exactly one network.
- **CLOSED**: PRIMARY passes in neither.
- **Also CLOSED**, whatever the PRIMARY says, if in either network:
  - PERM matches UBM: the 95% CI of MAE(pc) - MAE(c) on M >= 3 has lower bound <= 0 (as the retest's K4); or
  - the shuffled null is not beaten: rank p of the real M >= 3 delta MAE(a) - MAE(c) among 200 null reps is > 0.05 (floor 1/201).
- Implemented as `verdict()` in code/analysis.py, which is hashed below before any data.

## Secondary tests (reported, never decide)

1. Unmatched M >= 3 gain: a - c and a2 - c2, each network.
2. All-magnitude gain: a - c and a2 - c2, unmatched and SNR-matched, each network.
3. Transfer NC -> SC and SC -> NC, M >= 3 (a - c, a2 - c2, pc - c); SC -> NC also on NC ML M >= 3.
4. Gain within each magnitude type, refit within type, no type indicators: NC Md ('D'), NC ML ('L'), NC Mw ('W'); SC is ML only, so its main result is its ML result. M >= 3 and all magnitudes, a - c and a2 - c2 (M >= 3 only reported where n >= 10).
5. PERM vs UBM: pc - c and pc2 vs c2 / a2 vs pc2.
6. Shuffled null, 200 reps: rank p for a - c (decides an override) and for a2 - c2.
7. Per-tertile SNR-matched values; magnitude bins; distance terciles; UBM-only -> log snr and ratio-feature R^2; 3-component input; NC without type indicators.

## Dry run

Before the real analysis: (i) a synthetic random-feature file to check every code path; (ii) the retest's dry-run procedure on the first windowed year (magnitudes permuted, seed 99, a fake SC copy, 3 null reps, 50 bootstraps, --quick), checking only that code runs and metrics are at chance. Dry-run outputs deleted.

## Figure plan

SNR-matched gain by magnitude bin, NC and SC, across all three runs. This run: a - c and a2 - c2 per bin with CIs. R3-12 and the retest did not save SNR-matched results by magnitude bin; the figure shows what their saved outputs allow (R3-12: recomputed from its per-trace predictions on Drive if they contain SNR-refit columns, else its SNR-tertile values; retest: the pooled SNR-matched M >= 3 value and per-tertile values, since its per-trace prediction files were never uploaded), marked as such.

## My predictions (written before any waveform is read)

| Quantity | NC | SC |
|---|---|---|
| MAE (a2) HAND_FULL, all M | 0.27 | 0.24 |
| **PRIMARY: SNR-matched M>=3, a2 - c2** | **+0.010 [CI may include 0]** | **+0.030 [CI excl. 0]** |
| SNR-matched M>=3, a - c | +0.015 | +0.060 |
| Unmatched M>=3, a - c | +0.040 | +0.085 |
| Unmatched M>=3, a2 - c2 | +0.030 | +0.035 |
| All M, a - c | +0.027 | +0.045 |
| PERM: pc - c, M>=3 | +0.03 (CI excl. 0) | +0.05 (CI excl. 0) |
| Shuffled null p (a - c, M>=3) | 0.005 | 0.005 |
| Within ML ('L'), M>=3, a - c | 0.00 | (= main) |
| Within Md ('D'), all M, a - c | +0.02 | - |
| NC -> SC, M>=3, a - c | +0.02 | |
| SC -> NC, M>=3, a - c | +0.02 | |

Predicted verdict: **CLOSED** (neither network reaches 0.05 SNR-matched over HAND_FULL; the retest's unmatched gain over HAND_FULL was already below 0.05 in both), probability about 0.85; WEAK about 0.13; CONFIRMED about 0.02.

## Time box

Freeze the analysis by 2026-12-17 04:00 UTC with whatever years are windowed by then; unfinished years are listed.

## Limits

Public data only. UBM weights CC BY-NC 4.0: non-commercial research only. No operational early-warning claim is made from any result. CPU only, no GPU spend. Nothing is emailed, submitted or posted.
