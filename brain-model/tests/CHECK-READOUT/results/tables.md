## Flip family (Holm over the pre-registered cells)

| run | test | cell | encoder | readout | effect | p | p_holm | passes_holm | perm_p | perm_also_passes_uncorrected | FLIP |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chaos | H3 chaos orig-IAAFT | b | small | b | 0.0828 | 0.0011 | 0.0193 | True | 0.0266 | True | False |
| chaos | H3 chaos orig-IAAFT | c | small | c | 0.009 | 0.098 | 1 | False | 0.6101 | False | False |
| chaos | H3 chaos orig-IAAFT | d | small | d | 0.1023 | 0.0049 | 0.083 | False | 0.9216 | False | False |
| chaos | H3 chaos orig-IAAFT | e-a | base | a | 0.1673 | 0.0004998 | 0.01 | True | 0.0742 | False | True |
| chaos | H3 chaos orig-IAAFT | e-best | base | b | 0.2611 | 0.0004998 | 0.01 | True | 0.005 | True | False |
| orca | H2 UBM > HAND_best | b | small | b | -0.0315 | 0.8835 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | c | small | c | -0.0282 | 0.836 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | d | small | d | -0.0415 | 0.947 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | e-a | base | a | -0.038 | 0.9065 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | e-best | base | c | -0.0096 | 0.6505 | 1 | False | 1 | False | False |
| hypnosis | P1 true>sham | b | small | b | 0.0067 | 0.2307 | 1 | False | 0.0889 | False | False |
| hypnosis | P1 true>sham | c | small | c | 0.0012 | 0.4399 | 1 | False | – | False | False |
| hypnosis | P1 true>sham | d | small | d | -0.0019 | 0.6017 | 1 | False | 0.1012 | False | False |
| hypnosis | P1 true>sham | e-a | base | a | 0.0039 | 0.3583 | 1 | False | – | False | False |
| hypnosis | P1 true>sham | e-best | base | b | 0.0004329 | 0.4783 | 1 | False | – | False | False |
| hypnosis | P3 label hyp>control | b | small | b | 0.0151 | 0.0536 | 0.7664 | False | 0.0194 | True | False |
| hypnosis | P3 label hyp>control | c | small | c | 0.0105 | 0.1035 | 1 | False | – | False | False |
| hypnosis | P3 label hyp>control | d | small | d | 0.0117 | 0.0554 | 0.7664 | False | 0.1381 | False | False |
| hypnosis | P3 label hyp>control | e-a | base | a | 0.0186 | 0.0511 | 0.7664 | False | – | False | False |
| hypnosis | P3 label hyp>control | e-best | base | b | 0.0182 | 0.0409 | 0.6543 | False | – | False | False |

## chaos: every readout

| encoder | readout | ubm_metric | ubm | perm | hand | test | effect | p | wilcoxon_p | null_p | n_null | perm_effect | perm_p | H1_diff_vs_hand | H1_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | a | S1 AUC | 0.8846 | – | 0.8899 | H3 chaos orig-IAAFT | 0.003 | 0.4776 | 0.0109 | 0.4776 | 200 | – | – | -0.0053 | 0.6305 |
| small | b | S1 AUC | 0.8847 | 0.8637 | 0.8899 | H3 chaos orig-IAAFT | 0.0828 | 0.0011 | 0.0011 | 0.0004998 | 2000 | 0.124 | 0.0266 | -0.0052 | 0.624 |
| small | c | S1 AUC | 0.8846 | 0.8528 | 0.8899 | H3 chaos orig-IAAFT | 0.009 | 0.098 | 0.0435 | 0.098 | 50 | 0.041 | 0.6101 | -0.0053 | 0.6045 |
| small | d | S1 AUC | 0.8818 | 0.8633 | 0.8899 | H3 chaos orig-IAAFT | 0.1023 | 0.0049 | 0.0049 | 0.0004998 | 2000 | -0.0145 | 0.9216 | -0.0081 | 0.7235 |
| base | a | S1 AUC | 0.8919 | 0.8641 | 0.8899 | H3 chaos orig-IAAFT | 0.1673 | 0.0004998 | 1.766e-07 | 0.0004998 | 2000 | 0.0738 | 0.0742 | 0.002 | 0.4405 |
| base | b | S1 AUC | 0.8926 | 0.8702 | 0.8899 | H3 chaos orig-IAAFT | 0.2611 | 0.0004998 | 1.406e-13 | 0.0004998 | 2000 | 0.1821 | 0.005 | 0.0027 | 0.411 |

## orca: every readout

| encoder | readout | ubm_metric | ubm | perm | hand | test | effect | p | perm_effect | perm_p | H1_diff_vs_perm | H1_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | a | within-site AUC | 0.6057 | 0.5523 | 0.6381 | H2 UBM > HAND_best | -0.0324 | 0.884 | -0.0858 | 1 | 0.0534 | 0.001 |
| small | b | within-site AUC | 0.6066 | 0.5564 | 0.6381 | H2 UBM > HAND_best | -0.0315 | 0.8835 | -0.0817 | 1 | 0.0502 | 0 |
| small | c | within-site AUC | 0.6099 | 0.5575 | 0.6381 | H2 UBM > HAND_best | -0.0282 | 0.836 | -0.0806 | 1 | 0.0524 | 0 |
| small | d | within-site AUC | 0.5966 | 0.5439 | 0.6381 | H2 UBM > HAND_best | -0.0415 | 0.947 | -0.0942 | 1 | 0.0527 | 0.002 |
| base | a | within-site AUC | 0.6001 | 0.544 | 0.6381 | H2 UBM > HAND_best | -0.038 | 0.9065 | -0.0941 | 1 | 0.0561 | 0.001 |
| base | c | within-site AUC | 0.6285 | 0.5555 | 0.6381 | H2 UBM > HAND_best | -0.0096 | 0.6505 | -0.0826 | 1 | 0.073 | 0 |

## hypnosis: every readout

| encoder | readout | ubm_metric | ubm | ubm_macro | perm | hand | test | effect | dz | p | perm_effect | perm_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | a | S1 N1 AUC | 0.8183 | 0.9206 | 0.7279 | 0.7352 | P1 true>sham | 0.0048 | 0.069 | 0.3016 | 0.0065 | 0.1543 |
| small | a | S1 N1 AUC | 0.8183 | 0.9206 | 0.7279 | 0.7352 | P3 label hyp>control | 0.0143 | 0.2231 | 0.0661 | 0.0088 | 0.0871 |
| small | b | S1 N1 AUC | 0.8136 | 0.9218 | 0.7231 | 0.7352 | P1 true>sham | 0.0067 | 0.0941 | 0.2307 | 0.0082 | 0.0889 |
| small | b | S1 N1 AUC | 0.8136 | 0.9218 | 0.7231 | 0.7352 | P3 label hyp>control | 0.0151 | 0.2605 | 0.0536 | 0.0126 | 0.0194 |
| small | c | S1 N1 AUC | 0.8083 | 0.9197 | – | 0.7352 | P1 true>sham | 0.0012 | 0.021 | 0.4399 | – | – |
| small | c | S1 N1 AUC | 0.8083 | 0.9197 | – | 0.7352 | P3 label hyp>control | 0.0105 | 0.1864 | 0.1035 | – | – |
| small | d | S1 N1 AUC | 0.7974 | 0.9121 | 0.7217 | 0.7352 | P1 true>sham | -0.0019 | -0.0355 | 0.6017 | 0.0064 | 0.1012 |
| small | d | S1 N1 AUC | 0.7974 | 0.9121 | 0.7217 | 0.7352 | P3 label hyp>control | 0.0117 | 0.2377 | 0.0554 | 0.0055 | 0.1381 |
| base | a | S1 N1 AUC | 0.8547 | 0.935 | – | 0.7352 | P1 true>sham | 0.0039 | 0.0436 | 0.3583 | – | – |
| base | a | S1 N1 AUC | 0.8547 | 0.935 | – | 0.7352 | P3 label hyp>control | 0.0186 | 0.2524 | 0.0511 | – | – |
| base | b | S1 N1 AUC | 0.8532 | 0.9376 | – | 0.7352 | P1 true>sham | 0.0004329 | 0.0052 | 0.4783 | – | – |
| base | b | S1 N1 AUC | 0.8532 | 0.9376 | – | 0.7352 | P3 label hyp>control | 0.0182 | 0.2698 | 0.0409 | – | – |

