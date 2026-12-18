# P-A MEG side: results (2026-12-18)

**Verdict: NULL.** Frozen UBM-MEG (base) did not add to strong handcrafted MEG features on either dataset, holding out subjects. The preregistered decision rule was applied mechanically (code/verdict.py → results/verdict_mechanical.json).

Metric: mean within-subject AUC across held-out subjects (GroupKFold(8) by subject). HAND\* was HANDz + LR on both datasets, because LR beat a tuned GBM on HAND in both. The sign didn't flip with the classifier: GBM was worse on every arm.

## Primary test
| | D1 ds000117 faces vs scrambled (16 subj, 4732 trials) | D2 ds006012 shape outlier vs reference (20 subj, 6000 trials) |
|---|---|---|
| HAND\* (HANDz, LR) | 0.801 | 0.563 |
| UBM+HAND\* | 0.799 | 0.571 |
| **Δ (95% bootstrap CI)** | **−0.002 (−0.005, +0.001)** | **+0.008 (−0.002, +0.018)** |
| sign-flip p (one-sided) / Holm | 0.87 / 0.87 | 0.075 / 0.15 |
| subjects with Δ > 0 | 6 / 16 | 15 / 20 |
| shuffled-label null (200 reps): q95, p_null | +0.009, 0.56 | +0.007, **0.035** |
| PERM+HAND\* Δ | −0.004 | −0.005 |
| Δ ≥ +0.010? | no | no |
| **pass?** | **no** | **no** (misses Holm and the +0.010 bar) |

Predicted beforehand: D1 Δ +0.005, D2 Δ +0.003, verdict NULL (70%). D1 came out slightly below the prediction and D2 slightly above.

## All arms (mean within-subject AUC)
| arm | D1 LR | D1 GBM | D2 LR | D2 GBM |
|---|---|---|---|---|
| HAND | 0.797 | 0.784 | 0.557 | 0.542 |
| HANDz | **0.801** | 0.773 | **0.563** | 0.545 |
| RIEM (tangent space only) | 0.722 | 0.681 | 0.526 | 0.510 |
| UBM (token mean, z) | 0.679 | 0.658 | 0.548 | 0.534 |
| PERM | 0.644 | 0.619 | 0.516 | 0.506 |
| UBMtime (3 time tokens) | 0.688 | – | 0.571 | – |
| PERMtime | 0.662 | – | 0.524 | – |
| UBM+HAND\* | 0.799 | – | 0.571 | – |
| PERM+HAND\* | 0.797 | – | 0.559 | – |
| UBMtime+HAND\* | 0.798 | – | 0.586 | – |

## Controls and kill tests
| | D1 | D2 |
|---|---|---|
| K1: UBM − PERM alone (LR) | **+0.036, p = 0.0003** | **+0.032, p = 0.0015** |
| K2: Δ with head-position covariates | −0.002 | +0.008 |
| K2: time-in-run AUC (label from onset time alone) | 0.524 | **0.567** (see caveat) |
| K2: class share per run | 0.46–0.55 | 0.43–0.56 |
| K3: EOG/ECG-only AUC | 0.537 | 0.503 |
| K3: Δ after regressing out EOG/ECG | −0.004 | +0.010 (p = 0.034) |
| K4: Δ after dropping top-3 subjects | −0.004 | +0.0015 |
| K4: leave-one-subject-out range of Δ | −0.003 to −0.001 | +0.006 to +0.011 |
| K5: Δ with held-out runs | −0.002 | +0.007 (p = 0.039) |

On D2 no kill test removes the small gain, but the gain never reached the pass bar, so no kill test is needed to reject it. On D1 there's no gain to kill. K6 (HAND on SSS data) was declared for a D2 pass only and was not run.

## Secondary tests
- **S1: UBM alone vs HAND alone.** UBM loses clearly: −0.122 AUC on D1 and −0.016 on D2. It also loses to Riemannian features alone on D1 (−0.043) but beats them on D2 (+0.022), where everything is near chance.
- **S2: time curve.** UBM's tokens are not time-resolved. The pre-stimulus token (−0.5 to 0 s) already decodes at 0.672 on D1 and 0.565 on D2, while HAND in the same bin is at chance (0.525 and 0.497). Self-attention mixes the whole 1.5 s window into every token, so a per-token readout can't make a time-resolved curve. HAND's 50 ms curve on D1 is at chance before onset, rises at 0–50 ms (0.63) and peaks at 150 ms (M170, 0.75), then holds around 0.73 from 400 to 800 ms. On D2 it rises only slowly, from about 0.51 to a peak near 0.53 late in the epoch.
- **S3: few labelled subjects (LR, training on 2, 4 or 8 subjects).** D1 Δ = −0.004, −0.005, −0.002. D2 Δ = +0.007, +0.004, +0.006 (SD about 0.012). UBM does not help more when labels are scarce, matching W4-LABEL on EEG.

## What the D2 hint is and isn't
On D2, UBM+HAND\* gained +0.008 and the per-time-token readout gained +0.023 (CI +0.009 to +0.036, unadjusted p = 0.0025). That second number was not the preregistered primary. Three things make it a weak lead rather than a finding:
1. D2 is a floor task: HAND\* is only 0.563.
2. Every D2 subject saw the identical event sequence, and onset time alone predicts the label at 0.567, which is as well as HAND. UBM's pre-stimulus token decodes as well as its post-stimulus tokens (0.565 vs 0.562 and 0.567). That pattern fits slow drift or sequence position more than an oddball response.
3. On D2, UBM received SSS-cleaned data from its own processor, while HAND read raw IAS data (deviation 8). That favours UBM.

## Caveats
- Both datasets were in UBM's self-supervised MEG pretraining set (raw signals, no labels). That is the favourable case for UBM, and it still did not add.
- Epochs were 1.5 s (3 tokens), against 8 s pretraining windows. The trial rate forced this.
- GBM was tuned once per arm, not per fold (deviation 6). LR was primary on both datasets, so this doesn't affect the primary test.
