# Results table (SUBSTITUTE test, ds003570; n = 30 people: 18 Imp, 12 Cl)

Person-level ROC AUC (Imp = positive), 5-fold person-wise CV x 10 repeats, 95% person-bootstrap CI.

| Model | AUC [95% CI] |
|---|---|
| UBM | 0.505 [0.29, 0.72] |
| PERM | 0.449 [0.23, 0.66] |
| HAND | 0.440 [0.23, 0.67] |
| UBM+HAND | 0.491 [0.28, 0.70] |
| SEX_ONLY | 0.519 [0.27, 0.76] |
| AGE_HAND | 0.583 [0.37, 0.80] |
| BEHAV | 0.153 [0.03, 0.32] |
| NUISANCE | 0.301 [0.12, 0.52] |
| UBM+NUIS | 0.352 [0.15, 0.56] |
| PERM+NUIS | 0.356 [0.16, 0.58] |
| HAND+NUIS | 0.370 [0.17, 0.58] |

## Pre-registered comparisons (person bootstrap, one-sided p for diff ≤ 0)

| Comparison | ΔAUC | 95% CI | p |
|---|---|---|---|
| H1_UBM_vs_HAND | +0.065 | [-0.12, +0.23] | 0.238 |
| H2_UBM_vs_PERM | +0.056 | [-0.16, +0.28] | 0.299 |
| H4_UBMHAND_vs_HAND | +0.051 | [-0.12, +0.21] | 0.274 |
| PERM_vs_HAND | +0.009 | [-0.19, +0.19] | 0.469 |
| UBM_vs_SEX | -0.014 | [-0.30, +0.30] | 0.526 |
| UBM_vs_NUIS | +0.204 | [-0.00, +0.41] | 0.030 |
| UBMNUIS_vs_NUIS | +0.051 | [-0.18, +0.27] | 0.344 |
| UBM_vs_BEHAV | +0.352 | [+0.08, +0.61] | 0.006 |

## Shuffled-label null (single split, seed 0)

| Features | observed (seed 0) | null mean | null 95th pct | p | reps |
|---|---|---|---|---|---|
| UBM | 0.458 | 0.507 | 0.732 | 0.662 | 200 |
| PERM | 0.292 | 0.506 | 0.728 | 0.905 | 200 |

## Holm (family S-H1..S-H4)

| H | p | p_Holm |
|---|---|---|
| H1 | 0.238 | 0.952 |
| H2 | 0.299 | 0.952 |
| H3 | 0.662 | 0.952 |
| H4 | 0.274 | 0.952 |

## Kill tests (3 repeats; UBM, PERM, HAND side by side)

| Test | windows kept | UBM | PERM | HAND |
|---|---|---|---|---|
| K3_EMG_gate | 0.80 | 0.440 [0.22, 0.65] | 0.370 [0.16, 0.59] | 0.352 [0.16, 0.57] |
| K4_EYE_gate | 0.80 | 0.495 [0.28, 0.72] | 0.394 [0.19, 0.62] | 0.380 [0.18, 0.59] |
| K5_first_half | 0.50 | 0.491 [0.29, 0.71] | 0.440 [0.21, 0.67] | 0.361 [0.17, 0.58] |
| K5_second_half | 0.50 | 0.444 [0.23, 0.66] | 0.440 [0.22, 0.68] | 0.454 [0.24, 0.68] |
| K1c_within_sex_z | 1.00 | 0.481 [0.26, 0.71] | 0.403 [0.18, 0.63] | 0.398 [0.19, 0.63] |

### K1b within-sex AUC (from main scores)

| Features | men (Imp/Cl) | women (Imp/Cl) | mean |
|---|---|---|---|
| UBM | 0.518 (14/4) | 0.438 (4/8) | 0.478 |
| PERM | 0.607 (14/4) | 0.219 (4/8) | 0.413 |
| HAND | 0.607 (14/4) | 0.219 (4/8) | 0.413 |
| UBM+HAND | 0.500 (14/4) | 0.375 (4/8) | 0.438 |

## POST-HOC diagnostics (deviation #13, exploratory)

Mean within-fold AUC (15 folds, 3 repeats):

- UBM: 0.486 (sd 0.277)

Fit-free univariate person AUCs:

| Variable | AUC |
|---|---|
| sex_M | 0.722 |
| age | 0.447 |
| behav_rate | 0.461 |
| n_correct_func | 0.493 |
| n_correct_exem | 0.440 |
| line60 | 0.565 |
| logvar_raw | 0.449 |
| read_pnts | 0.484 |
| truncated_frac | 0.484 |
| HANDmean_relpow_1-4_front | 0.625 |
| HANDmean_relpow_1-4_cent | 0.532 |
| HANDmean_relpow_1-4_par | 0.509 |
| HANDmean_relpow_1-4_occ | 0.375 |
| HANDmean_relpow_4-8_front | 0.370 |
| HANDmean_relpow_4-8_cent | 0.394 |
| HANDmean_relpow_4-8_par | 0.398 |
| HANDmean_relpow_4-8_occ | 0.315 |
| HANDmean_relpow_8-13_front | 0.444 |
| HANDmean_relpow_8-13_cent | 0.463 |
| HANDmean_relpow_8-13_par | 0.542 |
| HANDmean_relpow_8-13_occ | 0.407 |
| HANDmean_relpow_13-30_front | 0.528 |
| HANDmean_relpow_13-30_cent | 0.569 |
| HANDmean_relpow_13-30_par | 0.509 |
| HANDmean_relpow_13-30_occ | 0.579 |
| HANDmean_relpow_30-75_front | 0.588 |
| HANDmean_relpow_30-75_cent | 0.653 |
| HANDmean_relpow_30-75_par | 0.630 |
| HANDmean_relpow_30-75_occ | 0.731 |
| HANDmean_front_theta_alpha | 0.468 |
| HANDmean_front_alpha_asym_F4-F3 | 0.463 |
| HANDmean_Fp_delta_blink | 0.630 |
| HANDmean_slope_front | 0.551 |
| HANDmean_slope_cent | 0.611 |
| HANDmean_slope_par | 0.583 |
| HANDmean_slope_occ | 0.681 |
| HANDmean_hjorth_mob | 0.560 |
| HANDmean_hjorth_comp | 0.449 |
| HANDmean_line_length | 0.597 |
| HANDmean_log_var | 0.579 |

Best single HAND feature |AUC| = 0.731, max-T permutation p = 0.433
