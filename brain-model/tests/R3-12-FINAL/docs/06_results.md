# R3-12 final confirmation: results

All numbers are trace-level, from 5 x 5 station x day held-out CV, unless marked. delta = MAE(reference) - MAE(new): positive means UBM helps. 95% CIs: cluster bootstrap over events, 2,000 reps. Raw tables: `results/main_tests.csv` (every test), `main_metrics.csv`, `main_strata.csv`, `main_{NC,SC}_null.csv`, `main_summary.json`. Analysis ran 17:31-17:50 UTC, once, with the pre-registered settings.

Model names (frozen from the retest): a = HAND_BASE; c = UBM + HAND_BASE; a2 = HAND_FULL (HAND_BASE + 11 amplitude-ratio / spectral features, "amplitude-ratio HAND"); c2 = UBM + HAND_FULL; b = UBM + distance; pc / pc2 = permuted-weight features in place of UBM.

## Data actually used (all new to the project)

| | NC broadband | SC broadband |
|---|---|---|
| Year files | 2012, 2013, 2015, 2020 | 2010 |
| HH traces in analysis | 42,814 (29,571 events, 192 stations) | 59,880 after the 60k cap (23,221 events, 176 stations) |
| Magnitude types | D 40,421, L 1,657, W 736 (type indicators in every model) | ML only |
| M >= 3 traces (events) | 1,632 (635) | 6,677 (1,179) |
| Retest, for comparison | 1,614 M >= 3 | 3,910 M >= 3 |

## PRIMARY test (decides the verdict)

SNR-matched (refit within log-snr tertiles, pooled) M >= 3 gain of UBM + HAND_FULL over HAND_FULL, a2 - c2. Pass = point >= 0.05 and CI lower bound > 0.

| | Point | 95% CI | n M>=3 | Pass? |
|---|---|---|---|---|
| **NC** | **+0.016** | [0.007, 0.024] | 1,632 | **no** (below 0.05) |
| **SC** | **+0.042** | [0.037, 0.048] | 6,677 | **no** (below 0.05) |

Per SNR tertile (a2 - c2, M >= 3): NC low +0.012 [-0.022, 0.045] (n 90), mid +0.025 [-0.000, 0.051] (n 210), high +0.015 [0.006, 0.024] (n 1,332). SC low +0.061 [0.048, 0.074] (n 703), mid +0.021 [0.013, 0.029] (n 1,311), high +0.046 [0.040, 0.051] (n 4,663).

## Override checks

| | NC | SC | Rule | Outcome |
|---|---|---|---|---|
| PERM matches UBM? MAE(pc) - MAE(c), M >= 3 | +0.028 [0.020, 0.036] | +0.056 [0.051, 0.061] | CLOSED if CI lower bound <= 0 | UBM beats PERM in both |
| Shuffled null, M >= 3 a - c (200 reps) | p = 0.005 (null 97.5% = 0.011) | p = 0.005 (null 97.5% = 0.005) | CLOSED if p > 0.05 | null beaten in both |

**Verdict by the pre-registered rule (`verdict()` in code/analysis.py): CLOSED.** The PRIMARY passes in neither network; the overrides do not apply (they would only have made it CLOSED anyway).

## Overall model performance (CV)

| | NC MAE | NC R^2 | NC MAE M>=3 | SC MAE | SC R^2 | SC MAE M>=3 |
|---|---|---|---|---|---|---|
| a HAND_BASE | 0.277 | 0.819 | 0.309 | 0.295 | 0.719 | 0.420 |
| c UBM + HAND_BASE | 0.250 | 0.857 | 0.273 | 0.230 | 0.839 | 0.307 |
| a2 HAND_FULL | 0.265 | 0.833 | 0.295 | 0.258 | 0.785 | 0.366 |
| c2 UBM + HAND_FULL | **0.249** | **0.857** | **0.270** | **0.225** | 0.838 | **0.303** |
| b UBM + distance | 0.312 | 0.788 | 0.338 | 0.343 | 0.693 | 0.517 |
| pc PERM + HAND_BASE | 0.271 | 0.832 | 0.301 | 0.269 | 0.774 | 0.363 |
| pc2 PERM + HAND_FULL | 0.260 | 0.843 | 0.292 | 0.242 | 0.813 | 0.337 |

## Secondary tests (reported, not deciding)

| Test (M >= 3 unless marked) | NC | SC |
|---|---|---|
| Unmatched, over HAND_FULL (a2 - c2) | +0.025 [0.017, 0.032] | +0.064 [0.058, 0.069] |
| Unmatched, over HAND_BASE (a - c) | +0.036 [0.026, 0.045] | +0.113 [0.105, 0.121] |
| SNR-matched, over HAND_BASE (a - c) | +0.017 [0.007, 0.026] | +0.076 [0.069, 0.082] |
| All magnitudes, a - c, unmatched | +0.027 [0.025, 0.029] | +0.066 [0.064, 0.067] |
| All magnitudes, a2 - c2, unmatched | +0.016 [0.015, 0.018] | +0.033 [0.031, 0.034] |
| All magnitudes, a2 - c2, SNR-matched | +0.011 [0.010, 0.012] | +0.023 [0.022, 0.024] |
| PERM gain over HAND_FULL (a2 - pc2) | +0.003 [-0.001, 0.007] | +0.029 [0.026, 0.033] |
| Shuffled null for a2 - c2 | p = 0.005 | p = 0.005 |
| 3-component input, a - c3 | +0.031 [0.020, 0.041] | +0.115 [0.108, 0.122] |

### Transfer between networks

| Direction | a - c | a2 - c2 | pc - c |
|---|---|---|---|
| NC -> SC (SC gets NC 'L' indicator), M >= 3 | **-0.042 [-0.049, -0.033]** | -0.002 [-0.007, 0.003] | -0.035 [-0.041, -0.029] |
| NC (ML only) -> SC, M >= 3 | -0.009 [-0.017, -0.001] | +0.024 [0.018, 0.031] | +0.041 [0.036, 0.046] |
| SC -> NC (no type indicators), M >= 3 | +0.128 [0.111, 0.146] | +0.035 [0.025, 0.044] | +0.053 [0.041, 0.065] |
| SC -> NC, NC ML M >= 3 only | +0.085 [0.065, 0.106] | +0.021 [0.007, 0.036] | +0.025 [0.008, 0.041] |

NC -> SC no longer transfers (the retest had +0.026). SC -> NC shows a large a - c gain, but HAND_BASE transfers badly in that direction (NC M >= 3 MAE 0.417 vs 0.309 in-network); over HAND_FULL the transfer gain is +0.035. Scale mismatch (SC ML vs NC mostly Md) dominates these numbers, as in both earlier runs.

### Within each magnitude type (NC, refit within type, no type indicators)

| Type | n (M >= 3) | M >= 3 a - c | M >= 3 a2 - c2 | all M a - c | all M a2 - c2 |
|---|---|---|---|---|---|
| Md ('D') | 40,421 (102) | +0.103 [0.058, 0.145] | +0.035 [0.012, 0.059] | +0.026 [0.024, 0.028] | +0.017 [0.015, 0.018] |
| ML ('L') | 1,657 (804) | +0.033 [0.018, 0.048] | +0.024 [0.012, 0.036] | +0.044 [0.033, 0.055] | +0.014 [0.006, 0.022] |
| Mw ('W') | 736 (726) | -0.024 [-0.035, -0.012] | -0.030 [-0.041, -0.017] | -0.023 [-0.034, -0.011] | -0.029 [-0.041, -0.017] |
| SC ML ('l') | = main SC result | +0.113 | +0.064 | +0.066 | +0.033 |

The retest's NC ML-only null (-0.007) does not repeat: here NC ML gives +0.033 (a - c) and +0.024 (a2 - c2). Within Mw, UBM makes things worse. NC without type indicators: M >= 3 a - c +0.093 [0.080, 0.104] (retest +0.098).

### SNR-matched gain by magnitude bin (this run)

| Bin | NC a2 - c2 | NC a - c | SC a2 - c2 | SC a - c |
|---|---|---|---|---|
| M < 1 | +0.016 | +0.013 | +0.055 | +0.070 |
| 1-2 | -0.002 | +0.012 | +0.012 | +0.044 |
| 2-3 | +0.025 | +0.044 | +0.022 | +0.053 |
| 3-4 | +0.020 [0.012, 0.029] | +0.023 [0.014, 0.033] | +0.040 [0.035, 0.045] | +0.074 [0.068, 0.081] |
| M >= 4 | -0.011 [-0.039, 0.015] (80 ev.) | -0.026 [-0.053, -0.001] | +0.065 [0.048, 0.081] (90 ev.) | +0.088 [0.067, 0.108] |

Only SC M >= 4 (90 events) clears 0.05 over HAND_FULL in any M >= 3 bin, and the pooled SC value does not.

### Distance terciles (a - c, M >= 3, unmatched)

NC near -0.026 [-0.084, 0.027] (n 73), mid +0.063 (n 316), far +0.032 (n 1,243). SC near +0.075 (n 571), mid +0.099 (n 1,856), far +0.125 (n 4,250).

### UBM-only features predict the HAND features (CV R^2)

log snr 0.93 (NC) / 0.87 (SC); band-wise SNR 0.81-0.96; centroid frequency of velocity 0.92 / 0.94; peak-over-MAD 0.92 / 0.47; band-power ratios 0.52-0.85; tau_p max 0.79 / 0.79.

## Predictions vs outcome

| Quantity | Predicted NC / SC | Observed NC / SC |
|---|---|---|
| MAE (a2), all M | 0.27 / 0.24 | 0.265 / 0.258 |
| **PRIMARY, SNR-matched M>=3 a2 - c2** | **+0.010 / +0.030** | **+0.016 / +0.042** |
| SNR-matched M>=3 a - c | +0.015 / +0.060 | +0.017 / +0.076 |
| Unmatched M>=3 a - c | +0.040 / +0.085 | +0.036 / +0.113 |
| Unmatched M>=3 a2 - c2 | +0.030 / +0.035 | +0.025 / +0.064 |
| All M a - c | +0.027 / +0.045 | +0.027 / +0.066 |
| PERM pc - c, M>=3 | +0.03 / +0.05 | +0.028 / +0.056 |
| Shuffled null p | 0.005 / 0.005 | 0.005 / 0.005 |
| NC ML-only M>=3 a - c | 0.00 | +0.033 |
| NC Md-only all M a - c | +0.02 | +0.026 |
| NC -> SC M>=3 a - c | +0.02 | -0.042 |
| SC -> NC M>=3 a - c | +0.02 | +0.128 |
| Verdict | CLOSED (p 0.85) | CLOSED |

NC came in almost exactly as predicted. SC came in larger than predicted on every gain, but its PRIMARY still fell short of 0.05. The two surprises were the transfers (NC -> SC turned negative; SC -> NC was large but driven by HAND's poor transfer) and NC ML-only (positive this time).

## Figures

- `figures/snr_matched_gain_by_magnitude_three_runs.png`: SNR-matched gain by magnitude bin, NC and SC, PRIMARY comparison (top) and over HAND_BASE (bottom), with the retest's and R3-12's values as far as their saved outputs allow (hollow = unmatched).
- `figures/primary_and_secondary_tests.png`: PRIMARY and secondary M >= 3 gains, both networks, against the 0.05 bar.
