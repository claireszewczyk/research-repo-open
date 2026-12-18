# Results: W2 #70 "Does a brain model think chaos is a seizure?"

All numbers come from `results/summary.json` (pre-registered tests) and `results/exploratory.json` (labelled exploratory). Logit = log-odds of "seizure" from the probe. Δ = logit(original) − logit(IAAFT surrogate of the same window), averaged over a recording's 8 windows. Chaotic family = Lorenz, Rössler, logistic map.

## 1. Data actually used

| | ds003029 (primary) | ds004100 (second) |
|---|---|---|
| Centres | NIH, JHH, UMMC (+ UMF, 1 patient) | HUP |
| Patients with SOZ channels and usable windows | 28 | 57 |
| 8-s windows (seizure) | 2,027 (924) | 3,791 (1,793) |
| Channel-windows (seizure) | 16,571 (7,464) | 27,766 (13,042) |
| Non-seizure class | pre-ictal baseline, same run (ends >= 15 s before onset) | separately recorded interictal runs |

Synthetic: 7 signals (6 pre-registered + an exploratory periodic reference) × 4 speed levels × 20 seeds × 8 windows = 4,480 windows, each with IAAFT, FT, shuffle, slope-matched-noise and time-reversed versions.

## 2. Primary family (ds003029, Holm over 5 tests)

| Test | Statistic | p | Holm p | Pass |
|---|---|---|---|---|
| H1 UBM beats HAND (held-out AUC) | 0.884 vs 0.890, diff −0.005 [−0.036, 0.024] | 0.63 | 1.00 | no |
| H2 real seizures: orig > own IAAFT (UBM) | Δ +0.56 logit (patient mean), 86% of patients > 0 | 8.6e-5 | 4.3e-4 | **yes** |
| H3 chaos > own IAAFT (UBM) | Δ +0.001 logit; Wilcoxon p 0.011, shuffled-label null p 0.378 (reported p = larger) | 0.378 | 1.00 | no |
| H3b UBM Δ > PERM Δ | UBM 0.001 vs PERM 0.07 / 0.40 / 0.18 | 0.998 | 1.00 | no |
| H5 UBM beyond HAND (residual Δ) | HAND explains R² = 0.95 of UBM's synthetic logit; residual Δ −0.21 | 0.995 | 1.00 | no |

Gate S1 passes: UBM held-out-patient AUC 0.884 (shuffled-label null mean 0.499, 95th pct 0.526, p = 0.005).

## 3. Real seizure detection, held-out patients

| Model | ds003029 AUC | median per-patient AUC | ds004100 AUC (within) | median per-patient | ds003029 -> ds004100 zero-shot |
|---|---|---|---|---|---|
| UBM | 0.884 | 0.953 | **0.931** | 0.991 | **0.852** |
| PERM0 / 1 / 2 | 0.858 / 0.861 / 0.847 | 0.88-0.90 | 0.874 / 0.871 / 0.868 | 0.94-0.98 | 0.798 / 0.799 / 0.799 |
| HAND | **0.890** | 0.943 | 0.863 | 0.963 | 0.804 |
| UBM+HAND | 0.889 | 0.946 | 0.931 | 0.998 | 0.856 |

- ds003029 bootstraps: UBM − HAND −0.005 (p 0.63); UBM+HAND − HAND −0.001 (p 0.51); UBM − mean PERM +0.024 [−0.008, 0.055] (p 0.07).
- ds004100 bootstraps: UBM − HAND **+0.068 [0.033, 0.107]** (p < 0.0005); UBM+HAND − HAND +0.068; UBM − mean PERM +0.046 [0.023, 0.074]. Not confirmatory: H1 failed on the primary dataset, and the pre-registration only confirms primary passes on the second dataset.
- K6 leave-one-centre-out (ds003029), UBM / HAND / PERM0: JHH 0.81 / 0.80 / 0.80, NIH 0.92 / 0.94 / 0.89, UMMC 0.90 / 0.91 / 0.90 (UMF 1 patient, 16 windows: 1.00 / 0.95 / 0.95, not counted). No centre is below 0.65, so K6 doesn't fire.

## 4. Is the seizure readout spectral? (H2 / K1)

| | ds003029 UBM | PERM (0/1/2) | HAND | ds004100 UBM | PERM (0/1/2) | HAND |
|---|---|---|---|---|---|---|
| Retention, IAAFT ictal vs non-seizure (AUC ratio) | **0.976** | 1.00 / 1.01 / 1.01 | 1.00 | **0.971** | 1.00 / 0.99 / 1.00 | 0.97 |
| Retention, FT | 1.005 | 1.01-1.02 | 1.04 | 0.942 | 0.99-1.01 | 0.98 |
| Δ logit orig − IAAFT (patient mean) | +0.56 | −0.11 / −0.00 / −0.08 | +0.28 | +1.09 | +0.02 / +0.15 / +0.00 | +0.84 |
| AUC orig ictal vs its own IAAFT | 0.527 | 0.50 / 0.51 / 0.49 | 0.516 | 0.566 | 0.50 / 0.52 / 0.50 | 0.584 |

**K1 fires on both datasets**: replacing every seizure window by a spectrum- and distribution-matched surrogate keeps 97-98% of UBM's seizure AUC. UBM does score real seizures a bit above their own surrogates (H2), and scrambled weights don't, but HAND shows the same effect (equal on ds004100, half as large on ds003029), and the effect size is small (AUC 0.53-0.57).

## 5. Synthetic signals: rank orderings (mean logit over 80 recordings per signal; most seizure-like first)

Predicted (pre-registered): UBM lorenz > rossler > logistic > pink > prng ≈ pi; HAND/PERM rossler > lorenz > pink > logistic > prng ≈ pi.

**Probe trained on ds003029**

| Model | Order | Kendall τ vs predicted | chaos − other (logit) | Mann-Whitney p (chaos > other) |
|---|---|---|---|---|
| UBM | logistic 8.58 > prng 4.15 > pi 4.11 > rossler 2.05 > pink 1.37 > lorenz −0.01 | −0.33 | +0.33 | 0.999 |
| PERM0 | rossler 3.85 > logistic 2.26 > pi 1.22 > prng 1.15 > pink 0.81 > lorenz −0.10 | −0.07 | +0.94 | 0.001 |
| HAND | rossler 20.4 > logistic 9.45 > lorenz 5.23 > prng 5.10 > pi 5.05 > pink 0.41 | +0.47 | +8.17 | < 1e-4 |
| UBM+HAND | logistic > rossler > prng > pi > pink > lorenz | −0.07 | +1.73 | 0.09 |

Shuffled-label null for the UBM chaos − other gap: null mean +0.23, p = 0.29. Periodic reference (exploratory): UBM 3.14, HAND 29.0.

**Probe trained on ds004100**

| Model | Order | τ | chaos − other | p |
|---|---|---|---|---|
| UBM | rossler 0.40 > logistic 0.39 > lorenz 0.23 > pi 0.11 > prng 0.10 > pink −2.54 | +0.33 | +1.12 | < 1e-4 |
| PERM0 | rossler 2.08 > logistic −0.83 > lorenz −0.93 > pink > pi > prng | +0.60 | +1.14 | < 1e-4 |
| HAND | rossler 9.88 > lorenz 6.44 > logistic 4.12 > prng > pi > pink | +0.60 | +5.04 | < 1e-4 |

So the ordering depends on which hospital's data trained the probe. With the ds004100 probe the hypothesised "chaos nearest seizures" order appears, but scrambled weights and HAND produce it just as strongly, mostly because pink noise drops to the bottom.

**kNN view** (fraction of seizure windows among the 25 nearest real channel-windows, UBM, orig / IAAFT): ds003029: logistic 0.86/0.85, prng 0.78/0.78, pi 0.78/0.77, pink 0.76/0.76, rossler 0.46/0.48, lorenz 0.38/0.37. ds004100: logistic 0.50/0.51, rossler 0.44/0.43, lorenz 0.30/0.29, prng 0.30/0.29, pi 0.29/0.28, pink 0.02/0.02. **Originals and their IAAFT surrogates have the same neighbours** to two decimals.

## 6. Synthetic signals: chaos vs its own surrogate (H3 and kill tests)

| | ds003029 probe | ds004100 probe |
|---|---|---|
| UBM Δ chaos (orig − IAAFT) | +0.001 (Wilcoxon p 0.011; null p 0.378) | −0.047 (p 0.71) |
| per signal UBM: lorenz / rossler / logistic | +0.16 / −0.70 / +0.55 | +0.18 / +0.10 / −0.43 |
| per signal UBM: pi / prng / pink (no structure to destroy) | +0.13 / +0.12 / −0.11 | +0.34 / +0.34 / −0.13 |
| per level UBM (1-4) | −0.45 / +0.50 / +0.01 / −0.06 | −0.04 / −0.15 / +0.14 / −0.13 |
| PERM0 / 1 / 2 Δ | +0.07 / +0.40 / +0.18 | −0.02 / +0.15 / −0.03 |
| HAND Δ | **+2.91** (p 1e-38) | **+3.27** (p 2e-26) |
| UBM+HAND Δ | +0.41 | +1.78 |
| UBM Δ vs FT surrogate | +0.05 | −0.18 |
| UBM Δ vs slope-matched Gaussian noise (orig − noise) | −4.02 (noise far more "seizure") | −6.73 |
| HAND Δ vs slope-matched noise | +9.66 | +0.04 |
| UBM orig − time-reversed | −0.14 (p 0.08, two-sided) | −0.12 |
| UBM Δ at Cz instead of T7 | +0.03 | +0.12 |
| H5 residual Δ (HAND -> UBM ridge, R²) | −0.21, p 0.995 (R² 0.95) | +0.03, p 0.006 (R² 0.90) |

Kill tests:
- K1 fires (retention 0.98 / 0.97).
- K2: Δ is ~0 for both surrogate types, so there is nothing to kill.
- K3 fires: Δ > 0 in only 1 of 4 levels (ds003029) and 1 of 4 (ds004100).
- K4 fires: PERM Δ ≥ UBM Δ on both datasets.
- K5 doesn't fire: pi − prng is −0.04 logit, p = 0.83 (ds003029), and +0.01, p = 0.93 (ds004100).
- K6 doesn't fire.
- K7 fires: null p = 0.378.
- K9 doesn't flip the sign (+0.03 / +0.12) and the order stays similar.

Second dataset: H3' Δ −0.047, p = 0.71 (doesn't replicate, as expected after the primary failure).

## 7. Exploratory (not pre-registered; `code/exploratory.py`)

- **E1, surrogate offset.** Under UBM, signals with no nonlinear structure (pi, prng) also score above their IAAFT surrogates (+0.12 on ds003029, +0.34 on ds004100). Chaos minus i.i.d. difference-in-differences: −0.05 (ds003029) and −0.23 (ds004100). HAND: +2.29 and +2.89. So UBM's small orig-vs-surrogate differences look like a generic surrogate offset, not chaos detection.
- **E2, where synthetic logits sit.** Median percentile among real windows' logits. ds003029: logistic 88th, prng/pi 75th, pink 69th, rossler 66th, lorenz 61st. ds004100: 58-64th for everything except pink (8th). Synthetic signals land inside the real range, not off the chart.
- **E3, what explains UBM's synthetic seizure logit.** Cross-validated R² from HAND: all 0.95 / 0.90; spectral-only subset (band powers, slope, offset, SEF, spectral entropy, Hjorth mobility/complexity) **0.89 / 0.85**; nonlinear-only (permutation entropy, time asymmetry, skew, kurtosis, peakiness) 0.43 / 0.57. On real windows the spectral subset gives R² 0.74 / 0.63.
- **E4.** Spearman of UBM synthetic logit with 1/f slope: 0.76 (ds003029) but 0.10 (ds004100). The two probes read different spectral directions, which is why their rank orders disagree.
