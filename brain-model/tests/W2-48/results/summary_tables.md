## primary_ds008836

Sessions 77, people 39 (kept 34), segments deep/shallow 401/455, windows 17117.

| Feature set | mean within-person AUC | segment-level AUC | pooled AUC | null p (200) |
|---|---|---|---|---|
| UBM_R | 0.530 | 0.546 | 0.523 | 0.020 |
| UBM_rand | 0.536 | 0.552 | 0.531 | n/a |
| PERM_R | 0.502 | 0.500 | 0.500 | 0.403 |
| UBM_Recg | 0.530 | 0.545 | 0.528 | 0.035 |
| HAND | 0.591 | 0.589 | 0.573 | 0.010 |
| UBM+HAND | 0.577 | 0.598 | 0.566 | 0.005 |
| UBMecg+HAND | 0.574 | 0.594 | 0.567 | n/a |
| HAND_cardiac | 0.527 | 0.526 | 0.514 | n/a |
| HAND_hep | 0.519 | 0.520 | 0.511 | n/a |
| HAND_spectral | 0.574 | 0.573 | 0.573 | n/a |
| HAND_move_eyes | 0.613 | 0.619 | 0.598 | n/a |

| Test | effect | p raw | p Holm | passed |
|---|---|---|---|---|
| P1 | +0.530 | 0.0199 | 0.0796 | False |
| P2 | -0.061 | 0.9966 | 1.0000 | False |
| P2b | -0.014 | 0.7016 | 1.0000 | False |
| P3 | -0.006 | 0.8500 | 1.0000 | False |
| P4 | +0.028 | 0.0066 | 0.0330 | True |

| Paired comparison | mean diff | 95% CI | p boot | p Wilcoxon | n |
|---|---|---|---|---|---|
| P2_UBM_vs_HAND | -0.061 | [-0.107, -0.016] | 0.9966 | 0.9887 | 34 |
| P2b_UBM+HAND_vs_HAND | -0.014 | [-0.064, +0.037] | 0.7016 | 0.6697 | 34 |
| P3_R_vs_random | -0.006 | [-0.017, +0.005] | 0.8500 | 0.8860 | 34 |
| P4_UBM_vs_PERM | +0.028 | [+0.005, +0.051] | 0.0066 | 0.0297 | 34 |
| K2_UBMecg+HAND_vs_HAND | -0.017 | [-0.063, +0.031] | 0.7680 | 0.7285 | 34 |
| K2_UBM_R_vs_UBM_Recg | +0.000 | [-0.015, +0.014] | 0.4850 | 0.2715 | 34 |

| Kill test (descriptive) | UBM_R | HAND | UBM+HAND | PERM_R | UBM_rand |
|---|---|---|---|---|---|
| K4_blocktype_sapo | 0.562 | 0.601 | 0.608 | 0.516 | 0.568 |
| K4_blocktype_silent | 0.490 | 0.523 | 0.497 | 0.515 | 0.493 |
| K6_conf_ge3 | 0.524 | 0.589 | 0.577 | - | - |

## second_ds001787

Sessions 33, people 20 (kept 9), segments deep/shallow 92/88, windows 3600.

| Feature set | mean within-person AUC | segment-level AUC | pooled AUC | null p (200) |
|---|---|---|---|---|
| UBM_R | 0.571 | 0.615 | 0.553 | 0.020 |
| UBM_rand | 0.575 | 0.620 | 0.555 | n/a |
| PERM_R | 0.543 | 0.556 | 0.521 | 0.010 |
| UBM_Recg | 0.602 | 0.614 | 0.586 | 0.010 |
| HAND | 0.610 | 0.606 | 0.593 | 0.080 |
| UBM+HAND | 0.588 | 0.630 | 0.565 | 0.020 |
| UBMecg+HAND | 0.618 | 0.639 | 0.593 | n/a |
| HAND_cardiac | 0.584 | 0.583 | 0.591 | n/a |
| HAND_hep | 0.567 | 0.577 | 0.544 | n/a |
| HAND_spectral | 0.573 | 0.569 | 0.535 | n/a |
| HAND_move_eyes | 0.550 | 0.557 | 0.511 | n/a |

| Test | effect | p raw | p Holm | passed |
|---|---|---|---|---|
| P1 | +0.571 | 0.0199 | 0.0995 | False |
| P2 | -0.039 | 0.8676 | 1.0000 | False |
| P2b | -0.022 | 0.7554 | 1.0000 | False |
| P3 | -0.005 | 0.6912 | 1.0000 | False |
| P4 | +0.028 | 0.1660 | 0.6640 | False |

| Paired comparison | mean diff | 95% CI | p boot | p Wilcoxon | n |
|---|---|---|---|---|---|
| P2_UBM_vs_HAND | -0.039 | [-0.110, +0.029] | 0.8676 | 0.7871 | 9 |
| P2b_UBM+HAND_vs_HAND | -0.022 | [-0.089, +0.036] | 0.7554 | 0.7871 | 9 |
| P3_R_vs_random | -0.005 | [-0.024, +0.017] | 0.6912 | 0.7871 | 9 |
| P4_UBM_vs_PERM | +0.028 | [-0.027, +0.080] | 0.1660 | 0.1797 | 9 |
| K2_UBMecg+HAND_vs_HAND | +0.008 | [-0.089, +0.103] | 0.4434 | 0.5000 | 9 |
| K2_UBM_R_vs_UBM_Recg | -0.032 | [-0.081, +0.019] | 0.8902 | 0.8750 | 9 |

| Kill test (descriptive) | UBM_R | HAND | UBM+HAND | PERM_R | UBM_rand |
|---|---|---|---|---|---|
| K4_blocktype_med | 0.571 | 0.610 | 0.588 | 0.543 | 0.575 |
