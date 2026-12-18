# Tables (generated 2026-12-17 11:20 UTC)

## Primary: within-night AUC, UBM-base + HANDz vs HANDz (wake vs N1)

| dataset | nights | HANDz | base+HANDz | gain | 95% CI | sign-flip p | Holm p | null p (reps) | null 95th pct | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| ds007181 | 59 | 0.908 | 0.918 | +0.0103 | [+0.004, +0.017] | 0.0003 | 0.0003 | 0.090 (200) | +0.0115 | False |
| hmc | 52 | 0.902 | 0.940 | +0.0385 | [+0.029, +0.049] | 0.0001 | 0.0002 | 0.005 (200) | +0.0122 | True |

## Every arm: mean within-night AUC (wake vs N1)

| arm | ds007181 | HMC |
|---|---|---|
| hgb_base+handz+periph+alpha | 0.921 | 0.941 |
| hgb_base+handz | 0.920 | 0.940 |
| base+handz+time | 0.919 | 0.942 |
| hand+base | 0.919 | 0.939 |
| base+handz+periph | 0.919 | 0.940 |
| noeye+handz | 0.918 | 0.936 |
| base+handz | 0.918 | 0.940 |
| base+handz+alpha | 0.918 | 0.939 |
| small+handz | 0.917 | 0.938 |
| attn_base+handz | 0.916 | 0.943 |
| shared+hand4z | 0.914 | nan |
| hgb_handz | 0.914 | 0.918 |
| hgb_handz+periph+alpha | 0.914 | 0.918 |
| hand | 0.913 | 0.904 |
| attn_perm+handz | 0.912 | 0.916 |
| perm+handz | 0.912 | 0.914 |
| handz+time | 0.908 | 0.902 |
| handz+periph | 0.908 | 0.903 |
| handz | 0.908 | 0.902 |
| attn_base | 0.906 | 0.934 |
| handz+alpha | 0.905 | 0.900 |
| base | 0.904 | 0.932 |
| hand4z | 0.902 | nan |
| small | 0.895 | 0.927 |
| noeye | 0.892 | 0.923 |
| eog+emg | 0.890 | 0.860 |
| eog | 0.889 | 0.846 |
| shared | 0.887 | nan |
| alphaonly | 0.878 | 0.844 |
| attn_perm | 0.876 | 0.868 |
| perm | 0.867 | 0.872 |
| emg | 0.726 | 0.761 |
| time | 0.634 | 0.571 |

## Paired gains (within-night AUC difference, mean over nights)

| contrast | ds007181 gain [95% CI] p | HMC gain [95% CI] p |
|---|---|---|
| small+handz vs handz | +0.0093 [+0.005, +0.013] p=0.000 | +0.0363 [+0.027, +0.047] p=0.000 |
| perm+handz vs handz | +0.0040 [-0.001, +0.008] p=0.045 | +0.0127 [+0.004, +0.022] p=0.003 |
| noeye+handz vs handz | +0.0105 [+0.006, +0.016] p=0.000 | +0.0344 [+0.025, +0.045] p=0.000 |
| base+handz vs perm+handz | +0.0063 [+0.003, +0.010] p=0.000 | +0.0259 [+0.018, +0.034] p=0.000 |
| base+handz+periph vs handz+periph | +0.0109 [+0.005, +0.017] p=0.000 | +0.0375 [+0.029, +0.047] p=0.000 |
| base+handz+alpha vs handz+alpha | +0.0120 [+0.006, +0.018] p=0.000 | +0.0399 [+0.030, +0.051] p=0.000 |
| base+handz+time vs handz+time | +0.0111 [+0.005, +0.017] p=0.000 | +0.0403 [+0.031, +0.051] p=0.000 |
| attn_base+handz vs handz | +0.0085 [+0.002, +0.016] p=0.007 | +0.0412 [+0.031, +0.053] p=0.000 |
| attn_perm+handz vs handz | +0.0041 [-0.001, +0.009] p=0.055 | +0.0144 [+0.007, +0.023] p=0.000 |
| attn_base+handz vs attn_perm+handz | +0.0044 [+0.000, +0.008] p=0.018 | +0.0269 [+0.019, +0.035] p=0.000 |
| handz vs hand | -0.0053 [-0.010, -0.000] p=0.974 | -0.0024 [-0.016, +0.011] p=0.623 |
| hand+base vs hand | +0.0058 [+0.002, +0.009] p=0.002 | +0.0351 [+0.025, +0.047] p=0.000 |
| base vs perm | +0.0365 [+0.026, +0.048] p=0.000 | +0.0595 [+0.047, +0.073] p=0.000 |
| base vs small | +0.0082 [+0.001, +0.016] p=0.013 | +0.0044 [+0.000, +0.008] p=0.020 |
| attn_base vs base | +0.0026 [-0.001, +0.007] p=0.112 | +0.0020 [-0.001, +0.005] p=0.124 |
| handz+periph vs handz | +0.0000 [-0.002, +0.002] p=0.489 | +0.0012 [-0.002, +0.005] p=0.286 |
| handz+alpha vs handz | -0.0022 [-0.004, -0.000] p=0.983 | -0.0020 [-0.006, +0.002] p=0.851 |
| handz vs alphaonly | +0.0301 [+0.022, +0.038] p=0.000 | +0.0575 [+0.043, +0.074] p=0.000 |
| base vs alphaonly | +0.0259 [+0.015, +0.037] p=0.000 | +0.0879 [+0.069, +0.109] p=0.000 |
| hgb_handz vs handz | +0.0065 [+0.001, +0.012] p=0.012 | +0.0162 [+0.007, +0.027] p=0.001 |
| hgb_handz+periph+alpha vs handz | +0.0063 [+0.001, +0.012] p=0.018 | +0.0169 [+0.007, +0.028] p=0.001 |
| base+handz vs hgb_handz | +0.0038 [-0.003, +0.010] p=0.126 | +0.0223 [+0.014, +0.031] p=0.000 |
| base+handz vs hgb_handz+periph+alpha | +0.0040 [-0.002, +0.010] p=0.106 | +0.0216 [+0.014, +0.029] p=0.000 |
| hgb_base+handz vs hgb_handz | +0.0061 [+0.001, +0.011] p=0.009 | +0.0223 [+0.014, +0.031] p=0.000 |
| hgb_base+handz+periph+alpha vs hgb_handz+periph+alpha | +0.0072 [+0.003, +0.012] p=0.001 | +0.0221 [+0.015, +0.029] p=0.000 |
| shared+hand4z vs hand4z | +0.0119 [+0.005, +0.020] p=0.000 | - |
| shared vs hand4z | -0.0158 [-0.031, -0.001] p=0.982 | - |

## Kill tests (rules in docs/premortem.md; binding only if the primary passes)

**ds007181**

```
{
 "K1_perm": {
  "perm_gain": 0.003965428600274932,
  "base_gain": 0.010311943258739112,
  "base_minus_perm": 0.006346514658464179,
  "p": 0.00019998000199980003,
  "fires": false
 },
 "K2_eye": {
  "noeye_gain": 0.010534428261260345,
  "full_gain": 0.010311943258739112,
  "ratio": 1.0215754680702576,
  "fires": false
 },
 "K3_periph": {
  "gain": 0.010930852060105361,
  "ci95": [
   0.005294383594505663,
   0.016851352781672223
  ],
  "ci_includes_0": false
 },
 "K4_alpha": {
  "gain": 0.012003233382137383,
  "ci95": [
   0.006268725158828661,
   0.01791876247864104
  ],
  "ci_includes_0": false
 },
 "K5_time": {
  "matched_gain": 0.015486748588207174,
  "matched_ci95": [
   0.008979851534363502,
   0.022362700149275504
  ],
  "matched_n_epochs": 6940,
  "time_only_auc": 0.6340022641307939,
  "gain_with_time": 0.011083866405880662,
  "gain_with_time_ci95": [
   0.005377310410413446,
   0.017355283346503336
  ],
  "fires": false
 },
 "K6_top5": {
  "gain_without_top5": 0.005905925925925927,
  "fires": false
 },
 "eog_only_auc": 0.8892582013355712,
 "emg_only_auc": 0.7259446036141947,
 "eog_emg_auc": 0.8901434411106333,
 "alpha_only_auc": 0.8775741457874705
}
```
**hmc**

```
{
 "K1_perm": {
  "perm_gain": 0.012655371796115188,
  "base_gain": 0.038526703730507005,
  "base_minus_perm": 0.02587133193439182,
  "p": 9.999000099990002e-05,
  "fires": false
 },
 "K2_eye": {
  "noeye_gain": 0.03438715940024778,
  "full_gain": 0.038526703730507005,
  "ratio": 0.8925538930292298,
  "fires": false
 },
 "K3_periph": {
  "gain": 0.03749096784257393,
  "ci95": [
   0.028939795919676693,
   0.04657808723547028
  ],
  "ci_includes_0": false
 },
 "K4_alpha": {
  "gain": 0.039858838321314864,
  "ci95": [
   0.029704973994336754,
   0.05099133663992429
  ],
  "ci_includes_0": false
 },
 "K5_time": {
  "matched_gain": 0.04840192563643592,
  "matched_ci95": [
   0.03604196382287447,
   0.06124377127780011
  ],
  "matched_n_epochs": 6978,
  "time_only_auc": 0.5711090030311723,
  "gain_with_time": 0.04031906807602744,
  "gain_with_time_ci95": [
   0.030804952879298717,
   0.05078725720541877
  ],
  "fires": false
 },
 "K6_top5": {
  "gain_without_top5": 0.029770851063829786,
  "fires": false
 },
 "eog_only_auc": 0.8455196939424603,
 "emg_only_auc": 0.7613535131537161,
 "eog_emg_auc": 0.8598884027488345,
 "alpha_only_auc": 0.8439759815997198
}
```

## Secondary

| dataset | S1 nights / transitions | latency HANDz | latency base+HANDz | shift (epochs, + = base earlier) [CI] | p | Holm p |
|---|---|---|---|---|---|---|
| ds007181 | 58 / 356 | 0.47 | -0.95 | +1.42 [+0.572, +2.323] | 0.001 | 0.003 |
| hmc | 52 / 393 | 1.83 | -0.05 | +1.88 [+0.614, +3.020] | 0.000 | 0.000 |

| dataset | N1 F1 HANDz | N1 F1 base+HANDz | gain [CI] | p | Holm p |
|---|---|---|---|---|---|
| ds007181 | 0.473 | 0.502 | +0.0290 [+0.010, +0.048] | 0.003 | 0.003 |
| hmc | 0.451 | 0.500 | +0.0486 [+0.022, +0.073] | 0.000 | 0.001 |

## Lab identification (balanced accuracy, ds007181 vs HMC, shared channels F4/C4/C3/O2)

{"ubm_base": 0.965703597973158, "hand_4ch": 0.8605534848348817, "handz_4ch": 0.7439356892780138}
