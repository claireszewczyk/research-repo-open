# R3-12 broadband retest: results

All numbers are trace-level, from station x day held-out CV, unless marked. delta = MAE(reference) - MAE(new): positive means UBM helps. 95% CIs are a cluster bootstrap over events (2,000 reps). Raw tables: `results/main_tests.csv`, `main_metrics.csv`, `main_strata.csv`, `main_{NC,SC}_null.csv`, `main_{NC,SC}_pred.csv`, `main_transfer_pred.csv`, `main_summary.json`. Analysis ran 15:01-15:24 UTC.

Model names: (a) HAND_BASE; (c) UBM + HAND_BASE; (a') HAND_FULL = HAND_BASE + 11 amplitude-ratio/spectral features; (c') UBM + HAND_FULL; (b) UBM + distance; PERM-c = permuted-weight features + HAND_BASE.

## Data actually used

| | NC broadband | SC broadband |
|---|---|---|
| Year files | 2010, 2011, 2014, 2021 | 2009, 2011 |
| HH traces in analysis | 51,026 (30,969 events, 217 stations) | 60,116 after the 60k cap (19,813 events, 185 stations) |
| Magnitude types | D 48,887, L 1,417, W 722 (type indicators in every model) | ML only |
| M >= 3 traces (events) | 1,614 (717) | 3,910 (440) |

That is 32x (NC) and 37x (SC) R3-12's 1,609-trace broadband set.

## Overall model performance (CV)

| | NC MAE | NC R^2 | NC MAE M>=3 | SC MAE | SC R^2 | SC MAE M>=3 |
|---|---|---|---|---|---|---|
| (a) HAND_BASE | 0.286 | 0.797 | 0.329 | 0.263 | 0.795 | 0.385 |
| (c) UBM + HAND_BASE | **0.259** | **0.834** | **0.286** | 0.215 | 0.858 | 0.291 |
| (a') HAND_FULL | 0.275 | 0.802 | 0.319 | 0.232 | 0.834 | 0.322 |
| (c') UBM + HAND_FULL | 0.259 | 0.830 | 0.287 | **0.211** | 0.856 | **0.283** |
| (b) UBM + distance | 0.332 | 0.730 | 0.356 | 0.281 | 0.759 | 0.434 |
| PERM-c | 0.277 | 0.811 | 0.319 | 0.244 | 0.820 | 0.349 |
| PERM-b | 0.415 | 0.595 | 0.417 | 0.349 | 0.639 | 0.676 |

## Pre-registered tests

| Test | NC broadband | SC broadband | Bar | Outcome |
|---|---|---|---|---|
| **H1** M>=3, a - c | **+0.044 [0.031, 0.055]** | **+0.094 [0.085, 0.105]** | >= 0.05, CI excl. 0, both | **FAIL** (NC below 0.05) |
| H2 all M, a - c | +0.028 [0.026, 0.029] | +0.048 [0.046, 0.050] | report | - |
| **K1** | triggered (NC) | not triggered | - | **NULL** |
| K2 M>=3, a' - c' (gain over HAND_FULL) | +0.032 [0.020, 0.041] | +0.039 [0.033, 0.046] | killed if CI incl. 0 or < 0.025 | not triggered |
| K3 M>=3, SNR-tertile refits pooled | **+0.016 [0.006, 0.025]** | +0.065 [0.058, 0.072] | killed if CI incl. 0 or < 0.025 | **would trigger (NC)** |
| K4 M>=3, PERM-c - c | +0.033 [0.023, 0.042] | +0.058 [0.051, 0.065] | NULL if CI incl. 0 | not triggered |
| K5 NC -> SC, M>=3, a - c | +0.026 [0.019, 0.034] | | at most WEAK if CI incl. 0 or < 0 | not triggered |
| Shuffled null, M>=3 delta (200 reps) | p = 0.005 (null 97.5% = 0.019) | p = 0.005 (null 97.5% = 0.003) | report | real gain far above null |

Verdict by the pre-registered rule (K1, K4, K2, K3, then K5): **NULL**, because K1 triggers in NC. K3 would also trigger in NC.

## What the amplitude-ratio features did (the "scale-free amplitude proxy" question)

- The ratio features help HAND by themselves: M>=3 MAE falls from 0.329 to 0.319 (NC) and from 0.385 to 0.322 (SC). In SC they take away about 60% of UBM's M>=3 gain (0.094 -> 0.039); in NC about 30% (0.044 -> 0.032).
- UBM still adds 0.03-0.04 on top of HAND_FULL in both networks, with CIs well clear of 0. So UBM is **partly** an amplitude-ratio proxy, not wholly.
- UBM-only features predict the ratio features well (CV R^2): log snr 0.91 / 0.90 (NC/SC); band-wise SNR 0.82-0.95; peak-over-MAD 0.90 / 0.83; centroid frequency 0.90 / 0.94. They predict the pure band-power ratios less well (0.38-0.84) and tau_p max 0.55 / 0.80.

## Controls

- **PERM:** permuted-weight features also help HAND (M>=3: +0.011 NC, +0.037 SC), which means part of the gain comes from any large random nonlinear feature bank of the scaled waveform. Real UBM weights beat PERM by +0.033 (NC) and +0.058 (SC) at M>=3, CIs excluding 0. Over HAND_FULL, PERM adds only +0.005 (NC) and +0.013 (SC), against +0.032 and +0.039 for UBM.
- **Shuffled null:** p = 0.005 (the floor for 200 reps) in both networks.
- **Station x day CV:** used throughout.

## SNR-matched bins (K3)

Refit within log-snr tertiles:

| | NC all M | NC M>=3 | SC all M | SC M>=3 |
|---|---|---|---|---|
| low snr | +0.030 | +0.015 [-0.023, 0.055] (n 114) | +0.052 | +0.124 [0.092, 0.158] (n 175) |
| mid snr | +0.027 | +0.005 [-0.017, 0.025] (n 314) | +0.044 | +0.121 [0.103, 0.141] (n 517) |
| high snr | -0.001 | +0.019 [0.007, 0.030] (n 1,186) | +0.035 | +0.053 [0.046, 0.060] (n 3,218) |
| pooled | +0.019 | **+0.016 [0.006, 0.025]** | +0.044 | +0.065 [0.058, 0.072] |

In NC, most of the M>=3 gain goes away once the models only compare traces of similar SNR. In SC it does not.

## Distance terciles

| | NC all M | NC M>=3 | SC all M | SC M>=3 |
|---|---|---|---|---|
| near | +0.017 | -0.008 [-0.061, 0.048] (n 83) | +0.030 | +0.035 [0.008, 0.062] (n 394) |
| mid | +0.011 | +0.114 [0.081, 0.143] (n 247) | +0.055 | +0.078 [0.058, 0.100] (n 812) |
| far | +0.055 | +0.034 [0.022, 0.045] (n 1,284) | +0.060 | +0.108 [0.099, 0.118] (n 2,704) |

## Magnitude bins (a - c)

| Bin | NC | SC |
|---|---|---|
| M < 1 | +0.007 | +0.066 |
| 1-2 | +0.027 | +0.035 |
| 2-3 | +0.057 | +0.054 |
| 3-4 | +0.044 [0.031, 0.056] | +0.090 [0.079, 0.101] |
| M >= 4 | +0.042 [0.012, 0.072] (87 events) | +0.141 [0.104, 0.176] (41 events) |

## Pre-registered sensitivity analyses (NC)

- **No magnitude-type indicators:** M>=3 gain +0.098 [0.084, 0.110]. Without the catalogue-type hint, UBM adds much more, so part of what UBM supplies in NC overlaps with "which magnitude scale was used", i.e. with event size.
- **ML-only (L, 1,417 traces, 815 at M>=3):** M>=3 gain -0.007 [-0.016, 0.003]; all magnitudes +0.000. Within a single NC magnitude scale, UBM adds nothing. This set is small (like R3-12's 1,609-trace broadband check), so it is weak evidence, but it points the same way as that check.

## Transfer, NC -> SC (K5)

- Fit on all NC, predict SC with the ML type indicator: M>=3 a - c = +0.026 [0.019, 0.034]; over HAND_FULL +0.019 [0.013, 0.026]. K5 not triggered.
- All magnitudes: +0.140, but HAND transfers badly (SC MAE 0.540, R^2 0.29), because NC is mostly Md and SC is ML. This is the same scale-mismatch artefact R3-12 found, now with one instrument type. The M>=3 number is the cleaner one.
- Fit on NC ML-only: M>=3 a - c = -0.033 [-0.040, -0.026]: UBM makes it worse.

## Secondary: 3-component input (C3/C4/Cz)

M>=3 a - c3: NC +0.044 [0.032, 0.055], SC +0.096 [0.085, 0.106]. Same as Z-only.

## Predictions vs outcome

| Quantity | Predicted NC / SC | Observed NC / SC |
|---|---|---|
| MAE (a), all M | 0.24 / 0.22 | 0.286 / 0.263 |
| H2 all M | +0.015 / +0.010 | +0.028 / +0.048 |
| H1 M>=3 | +0.02 / +0.015 | +0.044 / +0.094 |
| K2 over HAND_FULL, M>=3 | +0.005 / +0.005 | +0.032 / +0.039 |
| K4 PERM-c - c, M>=3 | +0.01 / +0.01 | +0.033 / +0.058 |
| K5 transfer, M>=3 | ~0 | +0.026 |
| UBM -> log snr R^2 | 0.95 / 0.95 | 0.91 / 0.90 |
| Verdict | NULL (p 0.75) | NULL |

I predicted the right verdict for the wrong reason. I expected the gain to collapse on single-instrument data. It did not: it grew, especially in SC. NC missed the bar narrowly, and its SNR-matched and ML-only checks are weak.

## Figures

- `figures/delta_mae_by_magnitude.png`: UBM gain over HAND_BASE by magnitude bin, NC and SC, with the 0.05 bar.
- `figures/gain_with_without_ratio_features.png`: M>=3 and all-magnitude gain over HAND_BASE vs over HAND_FULL, NC, SC and NC -> SC.
- `figures/shuffled_null_M3.png`: shuffled-label null of the M>=3 gain, both networks.
