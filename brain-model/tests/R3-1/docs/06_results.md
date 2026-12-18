# 06 Results

All numbers come from `results/`. Site-level AUCs on 31 MARRS sites (16 H, 15 D) unless stated.

## P1. Leave-one-country-out (primary): FAIL
| Arm | Pooled LOCO AUC | Mean per-country AUC |
|---|---|---|
| UBM (route B) | **0.650** | 0.672 |
| HAND (13 indices) | 0.637 | 0.711 |
| PERM (scrambled UBM) | 0.688 | 0.767 |
| Route A (x100 slow-down) | 0.508 | 0.517 |

- UBM - HAND = +0.013, 95% bootstrap CI [-0.192, +0.221]. Needed >= +0.05 with the CI above 0. **(a) fails.**
- Site-label permutation null (200 reps, within country): UBM p = 0.095 (null 95th pct 0.680, 99th 0.821); HAND p = 0.050. Needed p < 0.01. **(b) fails.**
- UBM - PERM = -0.037, CI [-0.187, +0.100]. The pretrained weights add nothing over scrambled ones.

Per-country AUC (`results/loco_auc.csv`; Kenya and Maldives have only 2 H vs 2 D sites, so their AUCs move in steps of 0.25):

| country   |   ubm |   hand |   perm |   routeA |
|:----------|------:|-------:|-------:|---------:|
| POOLED    |  0.65 |   0.64 |   0.69 |     0.51 |
| australia |  0.33 |   0.67 |   0.44 |     0.44 |
| indonesia |  0.78 |   0.89 |   0.89 |     0.56 |
| kenya     |  0.5  |   0.25 |   0.75 |     0.5  |
| maldives  |  0.75 |   0.75 |   0.75 |     0.75 |
| mexico    |  1    |   1    |   1    |     0.33 |

Drop-one-country (K4 table):

| dropped   |   auc_ubm |   auc_hand |   delta |
|:----------|----------:|-----------:|--------:|
| australia |     0.692 |      0.654 |   0.038 |
| indonesia |     0.644 |      0.556 |   0.089 |
| kenya     |     0.659 |      0.692 |  -0.033 |
| maldives  |     0.632 |      0.615 |   0.016 |
| mexico    |     0.645 |      0.692 |  -0.047 |

## P2. Moreton Bay transfer: FAIL
Trained on all 31 MARRS H/D sites, scored on 19 Moreton files (11 healthy Myora, 8 degraded Goat Island):

| Arm | File-level AUC |
|---|---|
| UBM | **0.489** |
| HAND | 0.500 |
| PERM | 0.500 |
| Route A | 0.648 |

Needed UBM > 0.65 and > HAND. UBM is at chance. Route A's 0.65 is the best number here, but route A is the secondary, notch-damaged route and was at chance in LOCO (0.508), so I don't read anything into it.

## P3 (idea #2). Restored sites between H and D: FAIL (0 of 3), for an interesting reason
With each country's LOCO model (`results/restored_placement.csv`):

| arm   | country   |   mean_H |   mean_D |   mean_R |   n_R | between   |
|:------|:----------|---------:|---------:|---------:|------:|:----------|
| ubm   | australia |   -0.099 |   -0.116 |   -0.067 |     1 | False     |
| ubm   | indonesia |    0.242 |   -0.018 |    0.354 |     6 | False     |
| ubm   | mexico    |   -0.116 |   -0.837 |    0.017 |     1 | False     |
| hand  | australia |    0.275 |    0.192 |    0.469 |     1 | False     |
| hand  | indonesia |    0.181 |   -0.052 |    0.248 |     6 | False     |
| hand  | mexico    |   -0.311 |   -0.64  |    0.05  |     1 | False     |

Restored sites don't land between healthy and degraded. They score **at or above the healthy mean** in all three countries, on both UBM and HAND. R sites came only from mid-campaign shards, so I re-checked against H/D clips from that same shard (exploratory, `results/exploratory_restored_same_shard.csv`). The pattern holds: R is above both H and D in all 3 countries for UBM and HAND.

| arm   | country   |   mean_H |   mean_D |   mean_R | between   | R_above_both   |
|:------|:----------|---------:|---------:|---------:|:----------|:---------------|
| ubm   | australia |   -0.095 |   -0.226 |   -0.067 | False     | True           |
| ubm   | indonesia |    0.316 |    0.047 |    0.354 | False     | True           |
| ubm   | mexico    |   -0     |   -0.814 |    0.017 | False     | True           |
| hand  | australia |    0.243 |    0.128 |    0.469 | False     | True           |
| hand  | indonesia |    0.204 |   -0.031 |    0.248 | False     | True           |
| hand  | mexico    |   -0.271 |   -0.601 |    0.05  | False     | True           |

The H-D axis puts restored reefs on the healthy side. That fits the MARRS team's own published finding that restored soundscapes recover. It is a statement about the axis, not about the UBM: HAND shows the same thing. Note n_R = 1 in Australia and Mexico.

## Boring twins
1. **Loudness / snapping shrimp.** Per-window robust scaling was applied; HAND includes band RMS and snap rate. UBM did not beat HAND, so nothing beyond loudness/indices needs explaining.
2. **Indices already do it.** HAND = UBM within noise (+0.01).
3. **Site fingerprint.** Site-ID decoding within country (train on one date block, test on the other; balanced accuracy over chance, normalised):

| country   |   ubm |   hand |   perm |
|:----------|------:|-------:|-------:|
| australia |  0.84 |   0.55 |   0.18 |
| indonesia |  0.61 |   0.43 |   0.22 |
| kenya     |  0.9  |   0.55 |   0.29 |
| maldives  |  0.71 |   0.57 |   0.31 |
| mexico    |  0.74 |   0.71 |   0.44 |

UBM decodes site ID much better than HAND (mean 0.76 vs 0.56, ratio 1.36x) but health no better. The pre-registered K3 threshold was 1.5x, so K3 does not formally fire, but the direction is the fingerprint story: UBM features are very site-specific and that doesn't turn into health information on new countries.
4. **Time of day / season.** Hours were matched (24 h kept in 4 countries, 14 in Indonesia). Date sensitivity (clip scores residualised on day-of-year within country):

| analysis          |   ubm |   hand |   perm |   routeA |
|:------------------|------:|-------:|-------:|---------:|
| boat_excluded     | 0.654 |  0.642 |  0.692 |    0.517 |
| date_residualised | 0.521 |  0.558 |  0.554 |    0.521 |

Removing date-linked variance pulls every arm toward chance (UBM 0.650 -> 0.521). Part of what separation there is tracks the recording date block, not the reef.
5. **Boat noise.** Dropping clips above each site's 95th percentile of 50-200 Hz energy changes nothing (UBM 0.654, HAND 0.642).

## Kill tests
| Kill | Fired? | Detail |
|---|---|---|
| K1 HAND >= UBM | No (barely) | UBM 0.650 vs HAND 0.638; gap +0.01 with CI spanning +-0.2 |
| K2 Moreton < 0.6 | **Yes** | UBM 0.489 |
| K3 fingerprint | No (by threshold) | site-ID ratio 1.36x < 1.5x; health doesn't beat HAND |
| K4 one country carries it | Moot | no overall effect to carry |
| K5 route A vs B sign | No | both >= 0.5 (route A 0.508, essentially chance) |
