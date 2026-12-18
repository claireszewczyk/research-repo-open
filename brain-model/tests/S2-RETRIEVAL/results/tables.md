# S2 tables

Verdict (mechanical): **STRONG**. Labs passing before kills: 3, after kills: 3. P2 condition met: True.

## Primary (macro P@5, other-subject neighbours)

| lab | n subj | n windows | HAND* | UBM* | PERM* | Δ1 [95% CI] | p_boot / p_perm | Holm | Δ3 AMP-resid both [CI] | Holm | UBM−PERM [CI] | pass → after kills |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| boas | 25 | 8125 | 0.604 (z) | 0.645 | 0.499 | **+0.042** [+0.022, +0.061] | 0.0000 / 0.0010 | 0.0080 | +0.065 [+0.042, +0.085] | 0.0080 | +0.146 [+0.120, +0.169] | True → True |
| surrey | 19 | 8891 | 0.626 (z) | 0.673 | 0.518 | **+0.047** [+0.033, +0.063] | 0.0000 / 0.0010 | 0.0080 | +0.074 [+0.060, +0.087] | 0.0080 | +0.154 [+0.142, +0.166] | True → True |
| eyes | 40 | 1667 | 0.885 (z) | 0.947 | 0.777 | **+0.062** [+0.044, +0.084] | 0.0000 / 0.0010 | 0.0080 | +0.062 [+0.040, +0.082] | 0.0080 | +0.170 [+0.142, +0.200] | True → True |

## P2: sleep without Wake (N1/N2/N3/REM in queries and pile)

| lab | HAND*_P2 | UBM* | PERM* | Δ2 [CI] | p_boot / p_perm | Holm | UBM−PERM [CI] | ART* P@5 | Δ2 after ART-resid both [CI] |
|---|---|---|---|---|---|---|---|---|---|
| boas | 0.632 (z) | 0.657 | 0.532 | **+0.025** [+0.003, +0.048] | 0.0135 / 0.0010 | 0.0135 | +0.124 [+0.097, +0.149] | 0.528 | +0.042 [+0.020, +0.065] |
| surrey | 0.633 (z) | 0.661 | 0.541 | **+0.028** [+0.020, +0.036] | 0.0000 / 0.0010 | 0.0080 | +0.120 [+0.108, +0.131] | 0.536 | +0.020 [-0.005, +0.043] |

## Kill tests

| lab | ART* P@5 (matches?) | Δ after ART-resid both [CI] → kill? | Δ after ART+AMP resid | TIME* P@5 (matches?) | CSLS Δ | mutual-NN Δ (coverage U/H) | hub skew U/H | min LOCO Δ | equal-count Δ (n/unit) | LOSO min Δ | ρ(Δ, n windows) | any kill |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| boas | 0.524 (False) | +0.065 [+0.045, +0.086] → False | +0.082 [+0.058, +0.106] | 0.235 (False) | +0.051 | +0.056 (0.47/0.64) | 3.6/2.3 | +0.016 | +0.049 (137) | +0.037 | -0.51 | False |
| surrey | 0.540 (False) | +0.064 [+0.049, +0.076] → False | +0.068 [+0.046, +0.089] | 0.239 (False) | +0.057 | +0.057 (0.52/0.67) | 2.8/2.4 | +0.038 | +0.048 (423) | +0.043 | -0.05 | False |
| eyes | 0.862 (False) | +0.044 [+0.024, +0.065] → False | +0.058 [+0.036, +0.080] | 0.505 (False) | +0.068 | +0.030 (0.55/0.62) | 2.9/2.4 | +0.045 | +0.069 (27) | +0.058 | -0.01 | False |

## Per-class Δ (UBM* − HAND*, P@5) and leave-one-class-out Δ

| lab | per-class Δ | LOCO Δ |
|---|---|---|
| boas | 0: +0.147, 1: +0.014, 2: +0.019, 3: +0.001, 4: +0.027 | −0: +0.016, −1: +0.049, −2: +0.048, −3: +0.052, −4: +0.046 |
| surrey | 0: +0.083, 1: +0.046, 2: +0.008, 3: +0.077, 4: +0.021 | −0: +0.038, −1: +0.047, −2: +0.057, −3: +0.040, −4: +0.053 |
| eyes | 0: +0.079, 1: +0.045 | −0: +0.045, −1: +0.079 |

## All arms (P1; macro P@1/5/20, mAP, hub skew)


**boas**

| arm                  |   macro_p1 |   macro_p5 |   macro_p20 |   macro_map |   hub_skew5 |
|:---------------------|-----------:|-----------:|------------:|------------:|------------:|
| ubm_base_ch|z        |      0.649 |      0.645 |       0.631 |       0.512 |       3.595 |
| ubm_base_tm|z        |      0.618 |      0.624 |       0.614 |     nan     |       2.547 |
| ubm_base_ch|raw      |      0.634 |      0.618 |       0.601 |     nan     |       5.052 |
| hand|z               |      0.613 |      0.604 |       0.588 |       0.447 |       2.275 |
| hand|raw             |      0.591 |      0.587 |       0.572 |       0.423 |       4.411 |
| hand|zw              |      0.593 |      0.578 |       0.557 |       0.361 |       2.479 |
| art|raw              |      0.523 |      0.524 |       0.501 |       0.366 |       3.412 |
| ubm_base_perm_ch|raw |      0.530 |      0.520 |       0.503 |     nan     |       4.137 |
| art|z                |      0.515 |      0.511 |       0.493 |       0.366 |       1.843 |
| ubm_base_perm_ch|z   |      0.517 |      0.499 |       0.473 |       0.365 |       4.810 |
| art|zw               |      0.504 |      0.487 |       0.462 |       0.308 |       2.393 |
| amp|raw              |      0.437 |      0.433 |       0.425 |     nan     |       3.746 |
| amp|z                |      0.420 |      0.417 |       0.421 |     nan     |       2.392 |
| emg|z                |      0.238 |      0.242 |       0.243 |     nan     |       0.786 |
| time|raw             |      0.229 |      0.235 |       0.240 |     nan     |       7.123 |
| time|z               |      0.217 |      0.221 |       0.216 |     nan     |      19.495 |

**surrey**

| arm                  |   macro_p1 |   macro_p5 |   macro_p20 |   macro_map |   hub_skew5 |
|:---------------------|-----------:|-----------:|------------:|------------:|------------:|
| ubm_base_ch|z        |      0.673 |      0.673 |       0.662 |       0.557 |       2.849 |
| ubm_base_tm|z        |      0.675 |      0.666 |       0.655 |     nan     |       2.282 |
| ubm_base_ch|raw      |      0.650 |      0.644 |       0.636 |     nan     |       3.607 |
| hand|z               |      0.631 |      0.626 |       0.614 |       0.472 |       2.416 |
| hand|raw             |      0.627 |      0.618 |       0.602 |       0.449 |       2.560 |
| hand|zw              |      0.616 |      0.602 |       0.581 |       0.358 |       1.905 |
| art|z                |      0.543 |      0.540 |       0.534 |       0.436 |       2.728 |
| art|raw              |      0.548 |      0.537 |       0.521 |       0.397 |       2.495 |
| ubm_base_perm_ch|z   |      0.533 |      0.518 |       0.501 |       0.395 |       6.831 |
| ubm_base_perm_ch|raw |      0.521 |      0.510 |       0.498 |     nan     |       5.976 |
| art|zw               |      0.515 |      0.493 |       0.471 |       0.309 |       2.573 |
| amp|raw              |      0.468 |      0.470 |       0.474 |     nan     |       6.880 |
| amp|z                |      0.451 |      0.450 |       0.455 |     nan     |       1.758 |
| emg|z                |      0.279 |      0.282 |       0.280 |     nan     |       0.701 |
| time|raw             |      0.242 |      0.239 |       0.241 |     nan     |       8.746 |
| time|z               |      0.223 |      0.209 |       0.204 |     nan     |      21.674 |

**eyes**

| arm                  |   macro_p1 |   macro_p5 |   macro_p20 |   macro_map |   hub_skew5 |
|:---------------------|-----------:|-----------:|------------:|------------:|------------:|
| ubm_base_ch|z        |      0.950 |      0.947 |       0.940 |       0.888 |       2.941 |
| ubm_base_tm|z        |      0.927 |      0.923 |       0.914 |     nan     |       2.264 |
| hand|z               |      0.889 |      0.885 |       0.872 |       0.789 |       2.364 |
| amp|z                |      0.872 |      0.872 |       0.870 |     nan     |       1.769 |
| ubm_base_ch|raw      |      0.873 |      0.865 |       0.854 |     nan     |       2.943 |
| art|z                |      0.881 |      0.862 |       0.837 |       0.710 |       2.145 |
| hand|zw              |      0.788 |      0.784 |       0.740 |       0.580 |       0.663 |
| art|raw              |      0.799 |      0.784 |       0.757 |       0.617 |       2.263 |
| hand|raw             |      0.792 |      0.781 |       0.757 |       0.645 |       2.421 |
| ubm_base_perm_ch|z   |      0.798 |      0.777 |       0.761 |       0.662 |       3.875 |
| art|zw               |      0.776 |      0.756 |       0.727 |       0.579 |       1.693 |
| ubm_base_perm_ch|raw |      0.758 |      0.744 |       0.724 |     nan     |       3.957 |
| amp|raw              |      0.767 |      0.741 |       0.727 |     nan     |       2.246 |
| time|z               |      0.499 |      0.505 |       0.499 |     nan     |       9.823 |
| time|raw             |      0.478 |      0.475 |       0.489 |     nan     |       2.005 |

## Cluster purity (k-means, k = number of classes)

| lab | arm | purity | ARI |
|---|---|---|---|
| boas | ubm_base_ch|z | 0.725 | 0.352 |
| boas | hand|z | 0.661 | 0.210 |
| boas | ubm_base_perm_ch|z | 0.579 | 0.077 |
| boas | art|raw | 0.615 | 0.144 |
| boas | amp|z | 0.595 | 0.157 |
| surrey | ubm_base_ch|z | 0.735 | 0.426 |
| surrey | hand|z | 0.627 | 0.231 |
| surrey | ubm_base_perm_ch|z | 0.563 | 0.148 |
| surrey | art|z | 0.534 | 0.169 |
| surrey | amp|z | 0.613 | 0.240 |
| eyes | ubm_base_ch|z | 0.938 | 0.766 |
| eyes | hand|z | 0.878 | 0.570 |
| eyes | ubm_base_perm_ch|z | 0.808 | 0.379 |
| eyes | art|z | 0.582 | 0.026 |
| eyes | amp|z | 0.857 | 0.510 |

## Few-shot label transfer (leave-one-subject-out; pile = all other subjects of the lab)

| lab | method | balanced acc | κ pooled | κ per-subject mean |
|---|---|---|---|---|
| boas | knn_ubm | 0.672 | 0.685 | 0.678 |
| boas | knn_hand | 0.643 | 0.643 | 0.637 |
| boas | lr_handz | 0.714 | 0.626 | 0.619 |
| boas | gbm_handz | 0.632 | 0.673 | 0.664 |
| surrey | knn_ubm | 0.713 | 0.717 | 0.715 |
| surrey | knn_hand | 0.678 | 0.682 | 0.678 |
| surrey | lr_handz | 0.707 | 0.655 | 0.653 |
| surrey | gbm_handz | 0.709 | 0.722 | 0.719 |
| eyes | knn_ubm | 0.961 | 0.922 | 0.920 |
| eyes | knn_hand | 0.896 | 0.791 | 0.786 |
| eyes | lr_handz | 0.966 | 0.933 | 0.931 |
| eyes | gbm_handz | 0.950 | 0.899 | 0.897 |

## Cross-lab retrieval (query lab → pile lab; z per recording; macro P@5; kNN-10 label transfer)

| direction | UBM* | PERM* | HAND z | ART z | AMP z | Δ UBM−HAND [CI] | kNN-UBM bacc / κ | kNN-HAND bacc / κ | LR-HANDz (trained on pile lab) bacc / κ |
|---|---|---|---|---|---|---|---|---|---|
| boas->surrey | 0.613 | 0.482 | 0.595 | nan | 0.378 | +0.017 [+0.003, +0.033] | 0.629 / 0.505 | 0.631 / 0.501 | 0.664 / 0.488 |
| surrey->boas | 0.608 | 0.493 | 0.549 | nan | 0.436 | +0.058 [+0.041, +0.079] | 0.634 / 0.686 | 0.597 / 0.614 | 0.581 / 0.532 |
