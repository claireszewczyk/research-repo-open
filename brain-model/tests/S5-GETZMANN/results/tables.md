# S5 tables

Verdict rule output: **KILLED** (P1 pass True, P2 pass True, any kill True)

Getzmann: 300 people, 13468 windows {'0': 6746, '1': 6722} (0 = EC, 1 = EO). P2 pile: 4627 windows {'ds004148': {'0': 1480, '1': 1480}, 'eyes': {'0': 835, '1': 832}}

## Primary contrasts

| test                                         |     ubm |   other | delta_ci                |   p_perm |   holm_p |   passed |
|:---------------------------------------------|--------:|--------:|:------------------------|---------:|---------:|---------:|
| P1 UBM* - HAA (macro P@5)                    |   0.924 |   0.888 | +0.036 [+0.029, +0.043] |    0.001 |    0.002 |    1.000 |
| P2 UBM* - HAA (balanced acc., ref labs only) |   0.855 |   0.775 | +0.080 [+0.068, +0.094] |    0.001 |    0.002 |    1.000 |
| P1 UBM* - PERM                               |   0.924 |   0.623 | +0.300 [+0.291, +0.310] |  nan     |  nan     |  nan     |
| P1 UBM* - HAND* (hand|z)                     |   0.924 |   0.886 | +0.038 [+0.030, +0.045] |  nan     |  nan     |  nan     |
| P2 UBM* - PERM                               | nan     | nan     | +0.200 [+0.185, +0.215] |  nan     |  nan     |  nan     |

## Kill tests

| kill                                    | value                   | fired   |
|:----------------------------------------|:------------------------|:--------|
| 1 AMP residualised (both arms)          | +0.072 [+0.063, +0.080] | False   |
| 2a ART* arm (art|z) P@5 vs UBM*-0.01    | 0.833 vs 0.914          | False   |
| 2b ART residualised                     | +0.062 [+0.053, +0.071] | False   |
| 3a TIME* arm (time|raw)                 | 0.516                   | False   |
| 3b TIME residualised                    | +0.037 [+0.030, +0.045] | False   |
| 4a FILE* arm (filep|z)                  | 0.925                   | True    |
| 4b FILE residualised                    | +0.011 [+0.001, +0.021] | False   |
| 5 CSLS / mutual-NN delta                | +0.036 / +0.018         | False   |
| 6 leave-one-class-out (EC, EO)          | +0.030, +0.041          | False   |
| 7 equal count (22/person/class)         | +0.036                  | False   |
| 8 leave-one-subject-out min             | +0.034                  | False   |
| (report) all twins jointly residualised | +0.057 [+0.049, +0.065] |         |
| (report) ART+AMP residualised           | +0.074 [+0.064, +0.082] |         |

## P1 arms (Getzmann, other-person neighbours)

| arm                  |   macro_p1 |   macro_p5 |   macro_p20 |   macro_map |   p5_EC |   p5_EO |   hub_skew |
|:---------------------|-----------:|-----------:|------------:|------------:|--------:|--------:|-----------:|
| filep|z              |      0.928 |      0.925 |       0.921 |     nan     |   0.927 |   0.923 |      4.402 |
| ubm_base_ch|z        |      0.932 |      0.924 |       0.914 |       0.797 |   0.921 |   0.926 |      6.759 |
| ubm_base_tm|z        |      0.910 |      0.903 |       0.891 |     nan     |   0.900 |   0.905 |      3.625 |
| haa|z                |      0.899 |      0.888 |       0.877 |       0.726 |   0.880 |   0.896 |      4.644 |
| hand|z               |      0.894 |      0.886 |       0.874 |       0.725 |   0.876 |   0.896 |      4.383 |
| art|z                |      0.841 |      0.833 |       0.820 |     nan     |   0.843 |   0.823 |      3.488 |
| amp|z                |      0.818 |      0.808 |       0.798 |     nan     |   0.800 |   0.817 |      2.167 |
| hand|zw              |      0.826 |      0.804 |       0.780 |     nan     |   0.806 |   0.802 |      1.095 |
| ubm_base_ch|raw      |      0.792 |      0.785 |       0.769 |     nan     |   0.783 |   0.787 |      2.948 |
| hand|raw             |      0.789 |      0.783 |       0.769 |     nan     |   0.771 |   0.795 |      2.742 |
| art|zw               |      0.772 |      0.758 |       0.738 |     nan     |   0.778 |   0.737 |      1.605 |
| art|raw              |      0.765 |      0.755 |       0.745 |     nan     |   0.745 |   0.764 |      2.404 |
| amp|raw              |      0.719 |      0.713 |       0.710 |     nan     |   0.691 |   0.734 |      2.545 |
| ubm_base_perm_ch|z   |      0.640 |      0.623 |       0.606 |       0.529 |   0.633 |   0.613 |      8.209 |
| ubm_base_perm_ch|raw |      0.612 |      0.601 |       0.591 |     nan     |   0.626 |   0.575 |      6.790 |
| filep|raw            |      0.576 |      0.576 |       0.576 |     nan     |   0.595 |   0.556 |      1.881 |
| time|raw             |      0.515 |      0.516 |       0.512 |     nan     |   0.522 |   0.510 |      3.084 |
| time|z               |      0.521 |      0.515 |       0.512 |     nan     |   0.517 |   0.513 |      5.771 |

## P2 arms (Getzmann labelled by kNN-10 from ds004148 + ds003478 only)

| arm                                |   bacc |   kappa |   bacc_only_ds004148 |   bacc_only_eyes |
|:-----------------------------------|-------:|--------:|---------------------:|-----------------:|
| ubm_base_ch                        |  0.855 |   0.711 |                0.856 |            0.842 |
| ubm_base_perm_ch                   |  0.656 |   0.311 |                0.666 |            0.576 |
| hand                               |  0.776 |   0.553 |                0.749 |            0.820 |
| art                                |  0.807 |   0.615 |                0.726 |            0.818 |
| amp                                |  0.657 |   0.314 |                0.628 |            0.682 |
| haa                                |  0.775 |   0.550 |                0.751 |            0.815 |
| LR on HANDz (supervised, ref labs) |  0.864 |   0.728 |              nan     |          nan     |

## Scaling curve (descriptive)

| n_ref_people   |   ubm |   haa |   delta |   delta_sd |
|:---------------|------:|------:|--------:|-----------:|
| 10             | 0.891 | 0.826 |   0.066 |      0.013 |
| 30             | 0.897 | 0.860 |   0.037 |      0.009 |
| 60             | 0.906 | 0.870 |   0.037 |      0.004 |
| all (P1)       | 0.924 | 0.888 |   0.036 |    nan     |

## P1 by age band (descriptive, group level)

| band   |   n_people |   delta |   ubm |   haa |
|:-------|-----------:|--------:|------:|------:|
| 20s    |         60 |   0.029 | 0.935 | 0.906 |
| 30s    |         60 |   0.033 | 0.925 | 0.892 |
| 40s    |         60 |   0.031 | 0.929 | 0.899 |
| 50s    |         60 |   0.040 | 0.909 | 0.868 |
| 60s    |         60 |   0.046 | 0.920 | 0.874 |

## Within-Getzmann label transfer (secondary, 10 grouped folds)

| method    |   bacc |   kappa |
|:----------|-------:|--------:|
| knn_ubm   |  0.948 |   0.895 |
| knn_haa   |  0.920 |   0.841 |
| lr_handz  |  0.946 |   0.892 |
| gbm_handz |  0.957 |   0.915 |

Chance (global label shuffle): {'ubm_base_ch|z': 0.49966594291542665, 'haa|z': 0.499863823762622}
Per-person sign test: [220, 73, 7] (pos/neg/tie), p = 1.4e-18; Spearman(per-person delta, EO-EC window count) = 0.059
