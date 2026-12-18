# W5 trained head cross-lab sleep: results

Preregistration: `docs/preregistration.md` (hashed 2026-12-17 11:49 UTC, before any data was built). Deviations D1–D5: `docs/deviations.md`. All numbers below come from `results/summary.json` (preregistered) or `results/posthoc_stacker.json` (labelled **post-hoc**).

Data: 329 nights / 39,480 scored epochs (≤120 per night, proportional to each night's own stage mix). BOAS 100, HMC 151 (83 HMC-35, 68 HMC-128), ZAN 58, SURREY 20. One night failed (ZAN sub-51, truncated EDF, the same night W3 excluded). Outer test: leave-one-lab-out, 4 folds.

## Headline (nulls first)

1. **Primary fails, and in the wrong direction.** Preregistered stack S-UBMadv (adversarial attention head on UBM-base + GBM-HAND, learned stacker) vs tuned GBM-HAND: **Δκ = −0.042, 95% CI [−0.074, −0.010]** (random effects, HKSJ, 4 labs). It loses in all four labs. Holm p = 1.0. **Verdict by rule: NULL.**
2. **The adversary did nothing.** Lab ID from the pooled representation: 0.878 without the adversary and 0.877 with it (chance 0.25). Kappa is also unchanged, with S-UBMadv vs S-UBM Δ = +0.000 [−0.003, +0.003]. The "lab-blind" manipulation failed, so this run does not test a lab-blind readout. It tests a trained attention readout with an inert adversary.
3. **Most of the loss comes from the preregistered stacker, not from UBM (post-hoc).** The same balanced-class LR stacker applied to GBM alone, with no head at all, already loses 0.036 [−0.068, −0.004]. With fairer combiners, UBM adds about nothing:
   - unbalanced learned stacker: Δ = +0.000 [−0.023, +0.024]
   - equal-weight average: Δ = −0.006 [−0.042, +0.030], pooled +0.003

   UBM is not separable from PERM under either combiner (Δ +0.006 and −0.000, both CIs span ±0.03).
4. **UBM-base tokens carry real sleep information, but less than HAND.** On its own, the UBM attention head scores κ 0.506, against 0.393 for the same head on PERM tokens (Δ +0.097 [+0.038, +0.156]) and 0.607 for the HAND-MLP.
5. **The label null passes, which is not news.** The reduced pipeline with real labels beats all 100 circularly shifted label reps (p = 0.0099). The head learns stage information, but that information is already in HAND.

## Arm scores (pooled κ over all 4 held-out labs; per-lab in summary.json)

| arm | pooled κ | BOAS | HMC | ZAN | SURREY | predicted |
|---|---|---|---|---|---|---|
| GBM-HAND (full training labs) | **0.633** | 0.626 | 0.629 | 0.639 | 0.683 | 0.635 |
| LR-HAND | 0.594 | 0.547 | 0.615 | 0.593 | 0.671 | — |
| UBM-ATT alone | 0.507 | 0.495 | 0.529 | 0.473 | 0.510 | 0.53 |
| UBM-ATT-adv alone | 0.506 | 0.491 | 0.530 | 0.474 | 0.509 | 0.53 |
| PERM-ATT-adv alone | 0.393 | 0.354 | 0.417 | 0.397 | 0.458 | 0.42 |
| HAND-MLP-adv alone | 0.607 | 0.564 | 0.618 | 0.616 | 0.689 | 0.60 |
| **S-UBMadv (primary)** | **0.601** | 0.571 | 0.613 | 0.602 | 0.622 | 0.638 |
| S-PERMadv | 0.605 | 0.564 | 0.618 | 0.619 | 0.646 | — |
| S-MLPadv | 0.608 | 0.567 | 0.615 | 0.629 | 0.668 | — |
| AVG-UBMadv (K4 ii) | 0.636 | 0.617 | 0.654 | 0.619 | 0.657 | — |
| AVG-PERMadv | 0.629 | 0.609 | 0.637 | 0.633 | 0.677 | — |
| AVG-MLPadv | 0.631 | 0.603 | 0.638 | 0.643 | 0.693 | — |
| *post-hoc:* GBM-80 alone | 0.629 | | | | | |
| *post-hoc:* balanced stacker on GBM-80 only | 0.602 | | | | | |
| *post-hoc:* Sunbal-UBMadv | 0.631 | | | | | |
| *post-hoc:* Sunbal-PERMadv | 0.616 | | | | | |

## Confirmatory family (random effects over 4 labs, one-sided, Holm over 3)

| test | Δ (RE) | 95% CI | p one-sided | Holm p | per lab (BOAS / HMC / ZAN / SURREY) |
|---|---|---|---|---|---|
| H1 S-UBMadv − GBM-HAND | −0.042 | [−0.074, −0.010] | 0.987 | 1.0 | −0.056 / −0.016 / −0.036 / −0.061 |
| H2 S-UBMadv − S-PERMadv | −0.009 | [−0.030, +0.013] | 0.856 | 1.0 | +0.006 / −0.005 / −0.016 / −0.024 |
| H3 S-UBMadv − S-MLPadv | −0.017 | [−0.053, +0.020] | 0.880 | 1.0 | +0.004 / −0.002 / −0.027 / −0.047 |

Primary pass requires H1 and H2 Holm p < .05 and H1 CI > 0, so it does not pass. **Verdict rule (§10): NULL.**

## Kill tests (reported for completeness; they matter only if the primary passes)

- **K1 PERM:** fires (H2 not significant).
- **K2 HAND-MLP:** fires (H3 CI includes 0).
- **K3 HMC-128:** fires. Δ HMC-35 −0.025, HMC-128 −0.005. RE over {BOAS, ZAN, SURREY, HMC-35} is −0.045 [−0.071, −0.020]. As in W3, HMC-128 looks better than HMC-35, but here both are ≤ 0.
- **K4 classifier:** does not fire, because there is no sign flip and both variants are also ≤ 0.
  - (i) logistic HAND in baseline and stack: −0.017 [−0.043, +0.009].
  - (ii) equal-weight average: −0.006 [−0.042, +0.030], pooled +0.003.
- **K5 one lab:** fires. Every leave-one-lab-out RE mean is negative (−0.037 to −0.050).
- **K6 null:** passes. Real reduced Δ −0.047, null mean −0.061, null 95th percentile −0.052, p = 1/101.
- **Seed flag:** none. Per-seed H1 values are −0.042, −0.043, −0.040.

## Secondary

**Lab identification** (balanced accuracy from the pooled representation r, mean over the 4 outer-fold heads; chance 0.25):

| representation | no adversary | adversary |
|---|---|---|
| UBM-ATT r | 0.878 | 0.877 |
| PERM-ATT r | 0.392 | 0.389 |
| HAND-MLP r | 0.489 | 0.430 |
| reference: raw UBM-base token mean | 0.876 | |
| reference: raw PERM token mean | 0.383 | |
| reference: HAND features | 0.794 | |

The adversary lowered lab ID only for the HAND-MLP (by 0.06). On UBM the trained representation stayed as lab-identifiable as the raw token mean. I had predicted it would fall to 0.60; that prediction was wrong. The chosen λ values were UBM [1.0, 0.1, 1.0, 1.0], PERM [0.1, 1.0, 0.1, 1.0] and MLP [0.1, 0.1, 0.3, 0.1]. The inner kappas differed by ≤ 0.003 across the λ grid in almost every fold, so the λ choice was essentially noise. The grid {0.1, 0.3, 1.0} was too weak to move a 3072-d attention-pooled representation built on 768-d frozen tokens.

**Adversary effect on kappa:** S-UBMadv − S-UBM = +0.000 [−0.003, +0.003]. For the heads alone, UBMadv − UBM = −0.000 [−0.005, +0.004].

**Within-lab vs cross-lab** (S-UBM non-adversarial vs GBM-HAND, 3-fold by night inside each lab, same balanced stacker):

- Within-lab Δ is −0.033 [−0.077, +0.011] (pooled: HAND 0.727 vs stack 0.697).
- The gap (within − cross) is +0.007 [−0.024, +0.037], against a predicted +0.015.

The stack loses inside a lab too, which again points to the stacker rather than lab shift.

**Per-stage F1** (S-UBMadv vs GBM-HAND, pooled, Holm over 5 stages):

| stage | ΔF1 | 95% CI | Holm p |
|---|---|---|---|
| W | +0.001 | [−0.008, +0.010] | 0.90 |
| N1 | +0.015 | [+0.001, +0.030] | 0.13 |
| N2 | **−0.064** | [−0.073, −0.056] | <0.001 |
| N3 | **+0.029** | [+0.016, +0.043] | <0.001 |
| REM | −0.007 | [−0.013, +0.000] | 0.13 |

N2, the majority class, loses while N1 and N3 gain. That is the signature of the balanced-class stacker moving predictions away from N2. It is not stage-specific information arriving from UBM.

## Post-hoc: why the stack loses (exploratory, D5)

| comparison vs GBM-HAND unless stated | RE Δ | 95% CI | pooled Δ |
|---|---|---|---|
| GBM-80 (refit on 80% of training nights) | −0.002 | [−0.015, +0.011] | −0.003 |
| balanced stacker on GBM-80 only (no head) | **−0.036** | [−0.068, −0.004] | −0.030 |
| unbalanced stacker on GBM-80 only | −0.005 | [−0.038, +0.028] | −0.014 |
| Sunbal-UBMadv | +0.000 | [−0.023, +0.024] | −0.002 |
| Sunbal-UBMadv − Sunbal-PERMadv | +0.006 | [−0.022, +0.033] | +0.015 |
| Sunbal-UBMadv − Sunbal-MLPadv | +0.002 | [−0.039, +0.043] | +0.015 |
| AVG-UBMadv | −0.006 | [−0.042, +0.030] | +0.003 |
| AVG-UBMadv − AVG-PERMadv | −0.000 | [−0.027, +0.027] | +0.007 |
| AVG-UBM (no adversary) | −0.006 | [−0.044, +0.033] | +0.005 |

Reading:
- The preregistered `class_weight="balanced"` stacker costs about 0.03 to 0.04 κ by itself.
- A second, smaller cost: the validation nights were also used for early stopping (D2), so the head looks better on them than on held-out labs and the stacker over-trusts it.
- Once those costs are removed, the UBM head adds +0.000 to +0.005 κ, consistent with W3's −0.007 and W4's null. It cannot be told apart from a head on permuted weights.

## Predictions vs outcome

| quantity | predicted | observed |
|---|---|---|
| κ GBM-HAND | 0.635 | 0.633 ✓ |
| κ UBM-ATT / -adv alone | 0.53 / 0.53 | 0.507 / 0.506 ≈ |
| κ PERM-ATT alone | 0.42 | 0.393 ≈ |
| κ HAND-MLP alone | 0.60 | 0.607 ✓ |
| κ S-UBMadv | 0.638 (Δ +0.003) | 0.601 (Δ −0.042) ✗ (stacker cost not anticipated) |
| lab-ID UBM-ATT / -adv | 0.85 / 0.60 | 0.878 / 0.877 ✗ (adversary inert) |
| within − cross gap | +0.015 | +0.007 ≈ |
| chosen λ | mostly 0.1–0.3 | mostly 1.0 for UBM, but the choice was flat |
| verdict | NULL (≈70%) | **NULL** ✓ |

## Limitations

- The adversary never reduced lab information in the UBM head. The specific claim "a lab-blind trained readout helps" was therefore not tested. Making the adversary work would take a stronger λ grid (up to about 10), a check during training that lab-ID falls on the training labs, or a different adversary placement.
- The preregistered stacker was a poor choice. I report its result as the confirmatory answer anyway, and give the fairer combiners only as exploratory.
- Kappa is computed on ≤120 proportionally sampled epochs per night, not on whole nights. GBM-HAND matching W3's whole-night 0.635 suggests this has little effect.
- There are 4 labs and 3 df, so the random-effects CIs are wide (about ±0.03). An effect smaller than about 0.02 κ cannot be detected with this design.
- SURREY has only 20 nights.
