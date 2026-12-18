# Secondary results and kill tests

UBM* = UBM-base-real:reg, PERM* = UBM-base-perm:reg. Metric: avg_top5_N200 unless noted (chance 0.025). Paired one-sided t-tests are descriptive (no Holm).


## Half A

| null (200 refits, training labels shuffled) | observed | null mean | null 95th pct | p |
|---|---|---|---|---|
| null|HAND32 | 0.1135 | 0.0253 | 0.0310 | 0.0050 |
| null_single_trial|HAND32 | 0.0536 | 0.0251 | 0.0268 | 0.0050 |
| null|UBM-base-real:reg | 0.0725 | 0.0247 | 0.0310 | 0.0050 |
| null_single_trial|UBM-base-real:reg | 0.0417 | 0.0250 | 0.0265 | 0.0050 |
| null|UBM-base-perm:reg | 0.0580 | 0.0253 | 0.0310 | 0.0050 |
| null_single_trial|UBM-base-perm:reg | 0.0328 | 0.0250 | 0.0269 | 0.0050 |

- UBM+HAND vs HAND32: 0.0735 vs HAND32, difference -0.0400 (p=0.999, 1/10 subjects higher)
- HAND63 minus HAND32: -0.0090 (two-sided p=0.081)
- UBM* minus PERM*: averaged +0.0145 (p=0.064); single-trial +0.0088 (p=0.000)
- UBM* minus HAND32, single-trial: -0.0120
- K3 EOG regression: UBM-base minus HAND32 = -0.0410 plain, -0.0285 after EOG regression (UBM-eog 0.0760, HAND-eog 0.1045)
- K2 spelling-only target: UBM* 0.0290 (p vs chance 0.035), HAND32 0.0325 (p 0.001)
- Hubness (largest share of queries where one candidate is in the top 5; candidates never in a top 5): HAND32: 0.208, 41.0; UBM-base-real:reg: 0.254, 41.9; UBM-base-perm:reg: 0.143, 17.9
- UBM minus PERM by size and view: small:tm +0.0060, small:pt +0.0020, small:reg +0.0125, base:tm +0.0050, base:pt +0.0135, base:reg +0.0145

## Half B

| null (200 refits, training labels shuffled) | observed | null mean | null 95th pct | p |
|---|---|---|---|---|
| null|HAND32 | 0.0990 | 0.0252 | 0.0310 | 0.0050 |
| null_single_trial|HAND32 | 0.0534 | 0.0250 | 0.0268 | 0.0050 |
| null|UBM-base-real:reg | 0.0710 | 0.0252 | 0.0305 | 0.0050 |
| null_single_trial|UBM-base-real:reg | 0.0405 | 0.0250 | 0.0268 | 0.0050 |
| null|UBM-base-perm:reg | 0.0580 | 0.0247 | 0.0305 | 0.0050 |
| null_single_trial|UBM-base-perm:reg | 0.0340 | 0.0250 | 0.0270 | 0.0050 |

- UBM+HAND vs HAND32: 0.0810 vs HAND32, difference -0.0180 (p=0.930, 3/10 subjects higher)
- HAND63 minus HAND32: -0.0110 (two-sided p=0.102)
- UBM* minus PERM*: averaged +0.0130 (p=0.120); single-trial +0.0065 (p=0.005)
- UBM* minus HAND32, single-trial: -0.0130
- K3 EOG regression: UBM-base minus HAND32 = -0.0280 plain, -0.0455 after EOG regression (UBM-eog 0.0685, HAND-eog 0.1140)
- K2 spelling-only target: UBM* 0.0275 (p vs chance 0.311), HAND32 0.0250 (p 0.500)
- Hubness (largest share of queries where one candidate is in the top 5; candidates never in a top 5): HAND32: 0.186, 38.6; UBM-base-real:reg: 0.194, 39.7; UBM-base-perm:reg: 0.130, 20.6
- UBM minus PERM by size and view: small:tm +0.0080, small:pt +0.0000, small:reg +0.0165, base:tm +0.0055, base:pt +0.0025, base:reg +0.0130

## Cross-subject (leave one subject out within each half; per-subject z-scoring, label-free)

| half / arm | avg top5 N200 | single-trial top5 N200 | n |
|---|---|---|---|
| A|HAND32 | 0.0675 | 0.0429 | 10 |
| B|HAND32 | 0.0660 | 0.0425 | 10 |
| A|UBM-base-real:pt | 0.0410 | 0.0311 | 10 |
| B|UBM-base-real:pt | 0.0435 | 0.0307 | 10 |
| A|UBM-base-perm:pt | 0.0410 | 0.0283 | 10 |
| B|UBM-base-perm:pt | 0.0410 | 0.0293 | 10 |
