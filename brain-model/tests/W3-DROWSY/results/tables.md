# W3 drowsy driving: all numbers

Primary ds004120: 22 drivers, 615 departure/control pairs (16-40 per driver). Sites: 8 T1 (64-ch), 14 T3 (256-ch).


**Mechanical verdict (pre-registered rules): NULL.** K2 time-on-task-only AUC 0.511 (matching OK).

## Models: leave-one-driver-out AUC

| model | mean per-driver AUC | pooled AUC |
|---|---|---|
| HANDz | 0.845 | 0.839 |
| HAND | 0.857 | 0.831 |
| STEER | 0.727 | 0.728 |
| TOT | 0.511 | 0.510 |
| EYEEEGz | 0.582 | 0.588 |
| small+HANDz | 0.833 | 0.830 |
| smallz | 0.663 | 0.663 |
| base+HANDz | 0.835 | 0.828 |
| basez | 0.662 | 0.663 |
| small_perm+HANDz | 0.830 | 0.828 |
| small_permz | 0.610 | 0.608 |
| base_perm+HANDz | 0.834 | 0.830 |
| base_permz | 0.612 | 0.612 |
| small_reg+HANDz | 0.838 | 0.830 |
| small_regz | 0.635 | 0.643 |
| small_sleep6+HANDz | 0.821 | 0.819 |
| small_sleep6z | 0.650 | 0.650 |
| small_raw+HAND | 0.851 | 0.785 |
| base_raw+HAND | 0.852 | 0.789 |
| small+STEER | 0.737 | 0.732 |
| small+EYEEEGz | 0.654 | 0.659 |
| base+EYEEEGz | 0.647 | 0.652 |
| N1+HANDz | 0.846 | 0.840 |

## Paired comparisons (per-driver Δ AUC; sign-flip p one-sided; driver-bootstrap 95% CI)

| comparison | A | B | Δ | 95% CI | p | Holm p |
|---|---|---|---|---|---|---|
| small+HANDz vs HANDz | 0.833 | 0.845 | -0.0125 | [-0.0278, +0.0013] | 0.9346 | 1.0000 |
| base+HANDz vs HANDz | 0.835 | 0.845 | -0.0106 | [-0.0193, -0.0017] | 0.9783 | 1.0000 |
| small_perm+HANDz vs HANDz | 0.830 | 0.845 | -0.0154 | [-0.0278, -0.0045] | 0.9894 |  |
| base_perm+HANDz vs HANDz | 0.834 | 0.845 | -0.0111 | [-0.0194, -0.0011] | 0.9795 |  |
| small_reg+HANDz vs HANDz | 0.838 | 0.845 | -0.0070 | [-0.0216, +0.0075] | 0.8037 |  |
| N1+HANDz vs HANDz | 0.846 | 0.845 | +0.0010 | [-0.0023, +0.0048] | 0.2949 | 0.8847 |
| small+HANDz vs small_perm+HANDz | 0.833 | 0.830 | +0.0029 | [-0.0087, +0.0140] | 0.3100 |  |
| base+HANDz vs base_perm+HANDz | 0.835 | 0.834 | +0.0005 | [-0.0089, +0.0091] | 0.4616 |  |
| small_raw+HAND vs HAND | 0.851 | 0.857 | -0.0058 | [-0.0128, +0.0011] | 0.9360 |  |
| base_raw+HAND vs HAND | 0.852 | 0.857 | -0.0052 | [-0.0155, +0.0049] | 0.8317 |  |
| small+STEER vs STEER | 0.737 | 0.727 | +0.0102 | [-0.0141, +0.0371] | 0.2372 |  |
| small+EYEEEGz vs EYEEEGz | 0.654 | 0.582 | +0.0722 | [+0.0388, +0.1102] | 0.0007 |  |
| base+EYEEEGz vs EYEEEGz | 0.647 | 0.582 | +0.0652 | [+0.0380, +0.0955] | 0.0001 |  |
| smallz vs small_permz | 0.663 | 0.610 | +0.0525 | [+0.0185, +0.0824] | 0.0036 |  |
| basez vs base_permz | 0.662 | 0.612 | +0.0505 | [+0.0268, +0.0736] | 0.0004 |  |

## Shuffled-label null (primary, 200 reps, labels swapped within pairs)

- UBMz-small+HANDz AUC: observed 0.833; null mean 0.500, 95th pct 0.535; p = 0.0050
- Δ vs HANDz: observed -0.0125; null mean -0.0018 (SD 0.0184), 95th pct +0.0321; p = 0.7363

## Kill tests

- **K1b_eog_gated_small**: Δ -0.0223 [-0.0447, -0.0019], p 0.9716, n 22, pairs kept 343
- **K5_noflat_small**: Δ -0.0166 [-0.0345, +0.0001], p 0.9546, n 21
- **K5_noflat_base**: Δ -0.0075 [-0.0171, +0.0026], p 0.9157, n 21
- **K6_small+HANDz vs HANDz**: jackknife_min=-0.015, jackknife_max=-0.0086, top_driver=ds004120_sub-06, top_share_of_positive=0.2619, per_site={'T1': 0.009267329009352704, 'T3': -0.024878935676087097}, drop_top_delta=-0.015, drop_top_ci=[-0.029374599848193555, -0.0009657447402118274]
- **K6_base+HANDz vs HANDz**: jackknife_min=-0.0131, jackknife_max=-0.0089, top_driver=ds004120_sub-19, top_share_of_positive=0.3712, per_site={'T1': 0.005525086575630736, 'T3': -0.019848338881674293}, drop_top_delta=-0.0131, drop_top_ci=[-0.02069517057805417, -0.004544898826248186]
- **K7_site_auc_HANDz**: 0.495
- **K7_site_auc_smallz**: 0.491
- **K7_site_auc_small_permz**: 0.458
- **K7_site_auc_basez**: 0.529

## Within-driver (secondary; 5-fold over pairs inside each driver)

- HANDz: 0.770
- small+HANDz: 0.765
- base+HANDz: 0.764
- small_perm+HANDz: 0.768
- small+HANDz vs HANDz: Δ -0.0050 [-0.0157, +0.0068], p 0.7964
- base+HANDz vs HANDz: Δ -0.0060 [-0.0191, +0.0074], p 0.8002
- small_perm+HANDz vs HANDz: Δ -0.0020 [-0.0194, +0.0143], p 0.5885

## Per-driver Δ (UBMz-small+HANDz − HANDz; UBMz-base+HANDz − HANDz)

| driver | site | pairs | HANDz | small Δ | base Δ |
|---|---|---|---|---|---|
| ds004120_sub-15 | T1 | 20 | 0.853 | +0.035 | -0.005 |
| ds004120_sub-06 | T1 | 21 | 0.617 | +0.041 | +0.014 |
| ds004120_sub-17 | T1 | 23 | 0.924 | +0.011 | +0.009 |
| ds004120_sub-20 | T1 | 16 | 0.840 | +0.004 | +0.023 |
| ds004120_sub-19 | T1 | 23 | 0.758 | +0.036 | +0.042 |
| ds004120_sub-13 | T1 | 17 | 0.754 | -0.003 | -0.024 |
| ds004120_sub-02 | T1 | 36 | 0.684 | -0.015 | -0.020 |
| ds004120_sub-01 | T1 | 36 | 0.792 | -0.035 | +0.005 |
| ds004120_sub-87 | T3 | 29 | 0.939 | +0.000 | -0.015 |
| ds004120_sub-108 | T3 | 33 | 0.838 | +0.011 | -0.004 |
| ds004120_sub-89 | T3 | 30 | 0.804 | +0.008 | -0.002 |
| ds004120_sub-76 | T3 | 25 | 0.907 | -0.088 | -0.046 |
| ds004120_sub-64 | T3 | 32 | 0.925 | -0.065 | -0.033 |
| ds004120_sub-58 | T3 | 22 | 0.884 | -0.093 | -0.043 |
| ds004120_sub-51 | T3 | 29 | 0.831 | +0.001 | -0.033 |
| ds004120_sub-86 | T3 | 32 | 0.878 | -0.008 | +0.019 |
| ds004120_sub-63 | T3 | 40 | 0.846 | -0.003 | -0.016 |
| ds004120_sub-84 | T3 | 17 | 0.924 | -0.017 | -0.021 |
| ds004120_sub-61 | T3 | 30 | 0.930 | +0.009 | -0.013 |
| ds004120_sub-92 | T3 | 34 | 0.834 | -0.033 | -0.013 |
| ds004120_sub-101 | T3 | 37 | 0.914 | -0.054 | -0.031 |
| ds004120_sub-56 | T3 | 33 | 0.917 | -0.016 | -0.025 |

## Sleep probe (BOAS, 20 people)

- windows 7443, counts W/N1/N2/N3/REM [2038, 694, 2000, 882, 1829]
- relative delta by stage [0.414, 0.453, 0.619, 0.869, 0.498] (W<N1<N2<N3 confirms the stage codes)
- person-grouped 5-fold N1-vs-rest AUC 0.820, macro AUC 0.905; gate (≥0.70) passed

## Second dataset: ds004118 Calibration (20 recordings, 150 pairs; trained on all primary drivers)

| model | mean per-recording AUC | pooled AUC |
|---|---|---|
| HANDz | 0.879 | 0.886 |
| HAND | 0.832 | 0.813 |
| STEER | 0.769 | 0.772 |
| EYEEEGz | 0.503 | 0.513 |
| small+HANDz | 0.879 | 0.880 |
| base+HANDz | 0.872 | 0.880 |
| small_perm+HANDz | 0.872 | 0.882 |
| base_perm+HANDz | 0.866 | 0.878 |
| small_reg+HANDz | 0.881 | 0.888 |
| small_sleep6+HANDz | 0.880 | 0.879 |
| smallz | 0.543 | 0.555 |
| basez | 0.551 | 0.555 |
| small_permz | 0.513 | 0.497 |
| base_permz | 0.532 | 0.527 |
| small_regz | 0.592 | 0.581 |
| small_sleep6z | 0.497 | 0.497 |
| small+EYEEEGz | 0.557 | 0.553 |
| base+EYEEEGz | 0.531 | 0.545 |
| small_raw+HAND | 0.847 | 0.764 |
| base_raw+HAND | 0.835 | 0.770 |
| N1+HANDz | 0.883 | 0.888 |

| comparison | Δ | 95% CI | p |
|---|---|---|---|
| small+HANDz vs HANDz | +0.0003 | [-0.0158, +0.0148] | 0.4882 |
| base+HANDz vs HANDz | -0.0069 | [-0.0220, +0.0083] | 0.8062 |
| small_perm+HANDz vs HANDz | -0.0069 | [-0.0204, +0.0050] | 0.8399 |
| base_perm+HANDz vs HANDz | -0.0121 | [-0.0260, +0.0020] | 0.9410 |
| small_reg+HANDz vs HANDz | +0.0020 | [-0.0105, +0.0132] | 0.3763 |
| small_sleep6+HANDz vs HANDz | +0.0011 | [-0.0117, +0.0132] | 0.4379 |
| N1+HANDz vs HANDz | +0.0048 | [-0.0021, +0.0129] | 0.1379 |
| small+EYEEEGz vs EYEEEGz | +0.0543 | [+0.0050, +0.1029] | 0.0232 |
| base+EYEEEGz vs EYEEEGz | +0.0284 | [-0.0333, +0.0876] | 0.1922 |
| small+HANDz vs small_perm+HANDz | +0.0072 | [-0.0084, +0.0241] | 0.2133 |
| base+HANDz vs base_perm+HANDz | +0.0053 | [-0.0136, +0.0240] | 0.2951 |

## Exploratory (not pre-registered)

- **smallz alone, window 0 (starts -30 s)**: 0.6044
- **smallz alone, window 1 (starts -22 s)**: 0.6406
- **smallz alone, window 2 (starts -14 s)**: 0.6158
- **smallz alone, window 3 (starts -8 s)**: 0.6266
- **basez alone, window 0 (starts -30 s)**: 0.6084
- **basez alone, window 1 (starts -22 s)**: 0.6474
- **basez alone, window 2 (starts -14 s)**: 0.623
- **basez alone, window 3 (starts -8 s)**: 0.6349
- **small+HANDz(no vehicle) vs HANDz(no vehicle)**: {"a": 0.8164498609344917, "b": 0.8285730659034608, "delta": -0.01212320496896908, "ci": [-0.02906804500137774, 0.0037082181516008687], "p_signflip": 0.9009549522523874}
- **[post hoc] CTX alone**: 0.8409536546181564
- **[post hoc] perturbation features alone**: 0.8431769448408041
- **[post hoc] small+CTX vs CTX**: {"a": 0.8270178409839712, "b": 0.8409536546181564, "delta": -0.013935813634185078, "ci": [-0.03342084137882428, 0.005010779927584043], "p_signflip": 0.8988550572471377}
- **[post hoc] small_perm+CTX vs CTX**: {"a": 0.8129028929821811, "b": 0.8409536546181564, "delta": -0.028050761635975294, "ci": [-0.048116649590229606, -0.00938730168564236], "p_signflip": 0.9953002349882506}
- **[post hoc] base+CTX vs CTX**: {"a": 0.8268933796024729, "b": 0.8409536546181564, "delta": -0.014060275015683325, "ci": [-0.030540444574625226, 0.002220007011981786], "p_signflip": 0.9351032448377581}
- **[post hoc] share of windows with >=1 perturbation onset (departure, control), mean over drivers**: [0.9973262032085561, 0.8222500116378043]
