# R3-46 Results

Run 16 Dec 2026, analysis finished 05:08 UTC (about 1 h 40 min into the 8-h box; code frozen at commit d09b25f plus the A6 change). All numbers come from `results/summary.json` and the CSVs beside it. Pre-registration SHA-256: `ebf597569d050615fa1d6444b2f0a91af86c428e3581870f42162b7e01e80c88`.

## Human probe (K5 gate): PASS

BOAS ds005555, 128 PSG nights / 100 people, split by person 80/20. 45,031 training and 9,997 held-out 8-s windows, 6 channels (F3, F4, C3, C4, O1, O2).

| Probe | Held-out wake vs NREM AUC | 5-class balanced acc. | N1+REM vs rest AUC |
|---|---|---|---|
| UBM | **0.916** | 0.680 | 0.878 |
| HAND | 0.899 | 0.664 | 0.854 |
| PERM | 0.891 | 0.582 | 0.827 |

The gate (UBM >= 0.85) passes. Two notes. HAND and even the permuted-weight encoder come close, so on this 6-channel montage UBM adds only a little over spectral features. And the stage-code check was overridden for REM (deviation A6).

## Gating: trance loses five times as many windows to the muscle/speech gate

| ds004040 | Windows | Lost at 95th-pct gate | Lost at 80th-pct gate |
|---|---|---|---|
| Rest | 2,683 | 142 (5.3%) | 540 (20.1%) |
| Trance | 2,692 | **689 (25.6%)** | **1,217 (45.2%)** |

Per medium the trance loss ranges from 0% to 84% (sub-011 84%, sub-002 81%, sub-001 45%, sub-005 42%, sub-013 30%); rest loss is 5% for everyone by construction. That fits mediums speaking during trance, which the dataset authors' paper reportedly found to be the main difference. After gating, 150 of 156 blocks keep at least one window. See `figures/gate_window_loss.png` and `results/gate_window_loss_per_medium.csv`.

## P1 (confirmatory): NOT MET

Per-medium d = trance minus rest block score, averaged over 2 sessions, n = 13.

| | Mean d | Median d | One-sided Wilcoxon p |
|---|---|---|---|
| **UBM** | 0.032 | 0.004 | **0.153** (needed < 0.01) |
| HAND | -0.006 | -0.000 | 0.682 |
| PERM | 0.034 | 0.022 | 0.024 |

- 7 of 13 mediums have d > 0. The mean is carried by one medium: **sub-006, d = 0.30**. Without sub-006 the mean is 0.009 (`results/lomo_mean_d.csv`). The sign doesn't flip under leave-one-out, so K4 as written isn't triggered, but the median (0.004) is the honest summary.
- Bootstrap mean(d_UBM - d_HAND): 95% CI [0.001, 0.090], excludes 0. Bootstrap mean(d_UBM - d_PERM): [-0.039, 0.043], doesn't. **The permuted-weight encoder shows the same or a larger trance-minus-rest shift (median 0.022, Wilcoxon p = 0.024)**, so whatever shift exists isn't specific to the trained UBM weights.

## Kill tests and twins

| Test | Result | Pass? |
|---|---|---|
| K1 HAND >= UBM | mean d HAND -0.006 < UBM 0.032 | pass |
| **K2 strict 80th-pct gate** | mean d 0.029, Wilcoxon p = 0.249 | **FAIL** |
| K3 mixed model (score ~ trance + block_index + line noise, medium/session random effects; 150 blocks) | trance coef 0.035, p = 0.002; block_index -0.004 (p = 0.26); line noise -0.002 (p = 0.89) | pass as written (but see note) |
| K4 leave-one-medium-out sign | never flips (min 0.009, without sub-006) | pass |
| K5 human gate | AUC 0.916 | pass |
| K6 hypnosis sign | P3 median opposite (below) | **FAIL (non-generalising)** |
| Twin 1 alpha restriction (O1/O2 alpha-peak ratio >= 1.5; kept 1,874/2,003 trance, 2,272/2,541 rest windows) | mean d 0.028, p = 0.249 | **FAIL** |
| Twin 4 drowsiness | trance vs drowsy-wake AUC 0.993, rest vs drowsy-wake AUC 0.979 | **uninformative** (device shift: any ds004040 window separates from BOAS) |
| Twin 4 descriptive | cosine(trance - rest, drowsy W - other W) = 0.33 | weakly aligned |
| Shuffled null (21 sessions with exactly 3+3 blocks) | p = 0.0008 | (descriptive) |

**Note on K3 and the shuffled null.** Both work on means of block scores, so they inherit sub-006's large shift: the mixed model has a random intercept per medium but no random slope for condition, so one medium with a big within-medium effect drives the fixed effect. The rank test across mediums (P1) is the pre-registered decision statistic, and it's null.

## P3 (second set, ds006437 hypnotherapy, n = 9): opposite sign

Trance window (descend stairs to ascend) minus same-session baseline, averaged over sessions 1, 4, 8: median d = **-0.022** (two-sided Wilcoxon p = 0.43). HAND -0.058, PERM -0.051. The prediction was the same sign as P1, so K6 fires. In both sets the effect is small and noisy relative to between-person variation.

## P2 (exploratory only; ratings mapping unconfirmed)

Assumed mapping ID 10k -> sub-0k, Day -> session, Session -> trance block. Within-medium Spearman of Unc vs block score, Fisher-pooled over 13 mediums: mean rho = -0.016, t-test p = 0.91. No hint of a graded relation. This plays no part in the verdict. `figures/rating_vs_score_EXPLORATORY.png`.

## Figures

- `figures/per_medium_paired.png`: per-medium rest vs trance for UBM, HAND, PERM.
- `figures/gate_window_loss.png`: % windows dropped by condition and gate.
- `figures/rating_vs_score_EXPLORATORY.png`: Unc vs block score (assumed mapping).
