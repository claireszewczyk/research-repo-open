# Results: W5 within-lab sleep meta-analysis

Every number below comes from `results/summary.json`. The full set is in `results/tables.md`, `results/scores.csv`, `results/per_lab_contrasts.csv` and `results/per_person_kappa.csv`. The forest plot is `results/forest_plot.png`.

**Data.** 188 nights, one per person, in 5 labs analysed separately with people held out (5-fold GroupKFold): BOAS 50, ZAN (ds007181) 50, HMC 50, SURREY 19, EESM19 19. The probe has about 72 anchors per night, natural stage proportions and ±2-epoch context for every arm.

## Headline (pre-registered)

**Mechanical verdict: NULL.** P1 fails, and P2 fails too. Two kill tests (K1 and K2) would also fire.

| | pooled | 95% HKSJ | DL-z 95% | 90% HKSJ | I² |
|---|---|---|---|---|---|
| **P1** Δκ(HAND+HANDz+UBM-base − HAND+HANDz) | **+0.028** | −0.013 to +0.070 | −0.002 to +0.058 | −0.003 to +0.060 | 0.66 |
| **P2** κ(UBM-base arm) − κ(PERM-base arm) | +0.018 | −0.012 to +0.049 | −0.002 to +0.039 | | 0.44 |
| PERM-base arm − baseline | +0.008 | −0.008 to +0.025 | | | 0.14 |

- **Equivalence (SESOI +0.015).** None of the three statements can be made. The data can't call the gain practically zero (the 90% CI reaches +0.060), can't call it smaller than the SESOI, and can't call it at least the SESOI. The pooled point (+0.028) sits right on earlier estimates (+0.02 to +0.04). The labs disagree, though, and five labs aren't enough to pin it down.
- **The labs split** (per-lab Δκ, subject bootstrap 95% CI):
  - SURREY +0.063 (+0.029 to +0.102)
  - HMC +0.054 (+0.017 to +0.094)
  - BOAS +0.037 (−0.009 to +0.090)
  - EESM19 +0.003 (−0.030 to +0.039)
  - ZAN −0.013 (−0.052 to +0.025)
- **Q = 11.7 on 4 df, I² = 66%.** This is real heterogeneity, not just noise around +0.03.

## Kill tests

Threshold: ½·Δ_P = +0.014.

| kill | fires? | value |
|---|---|---|
| K1 PERM matches UBM | **yes** | P2 CI includes 0 (+0.018, −0.012 to +0.049). In SURREY and HMC, scrambled weights alone add +0.023 and +0.021. |
| K2 tuned HAND erases it | **yes** | A tuned GBM on HAND+HANDz beats the LR baseline by **+0.064** (+0.022 to +0.107), more than twice what UBM adds to LR. UBM-base (32 PCs) on top of the GBM adds only +0.008 (−0.009 to +0.024). Only BOAS keeps a clear gain over GBM: +0.020 (+0.005 to +0.036). |
| K3 N3 in a few people | no | N3 isn't where the gain is: its F1 gain is +0.013, N1's is +0.039. But condition (ii) alone holds. Dropping each lab's top-2 people takes the pooled Δ to +0.011. |
| K4 EOG/EMG absorbs it | no | +0.028 with EXG+EXGz in the baseline |
| K5 time of night | no | +0.024 |
| K6 one lab carries it | no | Leave-one-lab-out points range from +0.019 (without SURREY) to +0.039 (without ZAN). Every LOLO HKSJ CI includes 0. |

## Secondary tests (Holm over 8; none significant)

| test | pooled | 95% HKSJ | p | p Holm |
|---|---|---|---|---|
| F1 N1 gain | +0.039 | −0.021 to +0.099 | 0.148 | 0.89 |
| F1 N3 gain | +0.013 | −0.018 to +0.044 | 0.316 | 1.00 |
| F1 REM gain | −0.003 | −0.029 to +0.023 | 0.776 | 1.00 |
| S4 GBM + UBM vs GBM | +0.008 | −0.009 to +0.024 | 0.272 | 1.00 |
| S5 UBMz − UBM (base) | −0.013 | −0.030 to +0.005 | 0.118 | 0.83 |
| S6 base − small | +0.004 | −0.016 to +0.023 | 0.614 | 1.00 |
| S7 UBM-small − baseline | +0.021 | −0.006 to +0.048 | 0.096 | 0.76 |
| S8 UBMz-base − baseline | +0.014 | −0.015 to +0.043 | 0.256 | 1.00 |

W and N2 F1 gains (reported, not tested) are +0.028 and +0.026.

**What it's made of, descriptively.** The gain is spread over W, N1 and N2 (F1 +0.03 to +0.04 each), with little in N3 and none in REM. It is not the W4 edges N3-amplitude artefact.

**UBMz vs UBM.** Per-night z-scoring of embeddings made things slightly worse here: −0.013 for base and −0.015 for small. UBMz still beats its own scrambled twin, PERMz (+0.020, +0.002 to +0.037, I² 0), so z-scored learned features carry something. They just aren't better than raw embeddings over a baseline that already has HANDz.

**Base vs small.** No difference (+0.004).

## Concentration

| lab | median per-person Δκ | % of people > 0 | lab Δ without top 2 |
|---|---|---|---|
| SURREY | +0.055 | 84% | +0.040 |
| HMC | +0.050 | 64% | +0.041 |
| BOAS | +0.022 | 52% | +0.009 |
| ZAN | −0.002 | 48% | −0.023 |
| EESM19 | −0.008 | 37% | −0.016 |

- **BOAS's gain is mostly two people.** In sub-45, baseline κ 0.16 rose to 0.83 with UBM. In sub-121 it rose from 0.11 to 0.43.
- **Exploratory, not pre-registered:** in every lab the largest per-person gains are in nights where HAND+HANDz breaks down (baseline κ 0.1–0.3). That looks more like UBM rescuing badly scaled or atypical nights than a uniform refinement. It is the same "HAND breaking" pattern the W3 mouse session found.
- The labs with no gain have the highest baseline (EESM19 κ 0.81) or the lowest (ZAN κ 0.54).

## Shuffled-label null

200 reps per lab, run under the reduced pipeline of D9: one split, max_iter 100.

| lab | null mean (SD) | observed Δ, same pipeline | p |
|---|---|---|---|
| BOAS | +0.020 (0.030) | −0.028 | 0.92 |
| ZAN | −0.008 (0.024) | −0.086 | 1.00 |
| SURREY | +0.014 (0.033) | +0.045 | 0.19 |
| HMC | −0.010 (0.026) | +0.114 | 0.005 |
| EESM19 | −0.023 (0.042) | +0.022 | 0.15 |

The single-fold, 100-iteration pipeline is noisy (its BOAS and ZAN observed values differ a lot from the full 5-fold numbers). Only HMC clears it. That fits the main analysis: HMC is the most consistent gain.

## Predictions vs outcome

- Predicted pooled +0.022 (range +0.010 to +0.035); observed +0.028.
- Predicted I² about 40%; observed 66%.
- Predicted PERM −0.010; observed +0.008. Scrambled weights helped a little, which is why P2 failed.
- Predicted the N1 gain right. REM did not gain, as predicted it would.
- Predicted GBM beats LR by 0.01–0.02; observed +0.064. K2 was flagged as a risk and fired.
- Predicted K4 would fire; it did not.
- Predicted HMC would be smaller; it was among the largest.
- Prior verdict probabilities: NULL 0.20, KILLED 0.30.
