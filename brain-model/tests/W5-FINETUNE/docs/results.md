# Results: W5 light fine-tuning sleep

All numbers come from `results/summary.json`, produced by `code/analyze.py` (the pre-registered analysis).
Data: 112 nights and 8,171 stage-stratified epochs (BOAS 30, HMC 32, ZAN 30, SURREY 20). ZAN sub-51 failed
the EDF size check, as W3 found, and was replaced by the next night in order. Kappas are on a near-balanced
stage sample, so they're **not comparable with W3's natural-prevalence kappas**. Encoder: UBM-tiny with its last
transformer block, final norm and a linear head fine-tuned (443,909 trainable parameters). Every arm was run with
3 seeds; numbers are seed means, and ± is the SD across seeds.

## Headline (pre-registered, setting B = leave-one-lab-out): NULL

Fine-tuning made UBM-tiny better on its own, and it now clearly beats both of its twins. But stacked on a tuned
GBM over expert handcrafted features, it adds **+0.007 κ, CI −0.015 to +0.029**, in labs it hasn't seen. That's
not significant, and almost all of it comes from one lab (HMC).

| arm (setting B, 4 held-out labs) | pooled κ | BOAS | HMC | ZAN | SURREY |
|---|---|---|---|---|---|
| (1) GBM-HAND (expert baseline) | 0.647 ± 0.002 | 0.696 | 0.610 | 0.666 | 0.612 |
| (2) frozen tiny + linear probe | 0.500 | 0.541 | 0.491 | 0.486 | 0.482 |
| (3) fine-tuned tiny (FT) | 0.527 ± 0.006 | 0.560 | 0.514 | 0.519 | 0.518 |
| **(4) FT + GBM-HAND (stack)** | **0.655 ± 0.007** | 0.706 | 0.635 | 0.663 | 0.606 |
| (5) PERM-start FT | 0.410 ± 0.005 | 0.391 | 0.425 | 0.426 | 0.390 |
| (5s) PERM-FT + GBM | 0.647 ± 0.003 | 0.699 | 0.612 | 0.666 | 0.602 |
| (6) scratch CNN (444,677 params) | 0.479 ± 0.012 | 0.487 | 0.498 | 0.474 | 0.443 |
| (6s) CNN + GBM | 0.648 ± 0.008 | 0.700 | 0.624 | 0.662 | 0.592 |
| ref: frozen tiny + GBM | 0.652 ± 0.002 | 0.700 | 0.629 | 0.665 | 0.603 |

Confirmatory family (random effects over the 4 held-out labs, HKSJ CI, one-sided p, Holm over 3):

| test | estimate | 95% CI (HKSJ) | p | p Holm | predicted |
|---|---|---|---|---|---|
| **H1 FT+GBM − GBM** | **+0.007** | **[−0.015, +0.029]** | 0.20 | 0.20 | +0.005 |
| H2 FT − PERM-FT | +0.120 | [+0.061, +0.179] | 0.004 | 0.011 | +0.05 |
| H3 FT − CNN | +0.053 | [+0.009, +0.096] | 0.015 | 0.031 | 0 |

- H1 per held-out lab (seed mean, night-bootstrap CI): BOAS +0.010 [−0.001, +0.022], **HMC +0.025
  [+0.011, +0.038]**, ZAN −0.003 [−0.019, +0.012], SURREY −0.005 [−0.020, +0.007]. Positive in 2 of 4.
  I² = 74%. A DerSimonian–Laird z-interval, which is less conservative, also includes 0 (−0.007 to +0.020).
- Per seed (pooled κ, FT+GBM vs GBM): seed 0 0.650 vs 0.645, seed 1 0.663 vs 0.649, seed 2 0.652 vs 0.647.
- **Verdict by the pre-registered rule: NULL** (H1 not significant). The K3 kill would also have fired.
- Predictions: I predicted NULL with H1 ≈ +0.005, and it came in at +0.007. I under-predicted the twins: I
  expected FT ≈ CNN, but FT beat the CNN by 0.05 and PERM-FT by 0.12.

## Kill tests (pre-registered; applied only if H1 had been significant)

| test | result | fires? |
|---|---|---|
| K1 PERM twin | H2 significant (Holm 0.011); PERM-FT+GBM − GBM = −0.000 [−0.009, +0.009] | no |
| K2 scratch CNN | H3 significant (Holm 0.031); CNN+GBM − GBM = −0.001 [−0.024, +0.022] | no |
| **K3 one lab carries it** | drop BOAS +0.006, **drop HMC +0.001**, drop ZAN +0.010, drop SURREY +0.011 | **yes** (≤ +0.005 without HMC) |
| K4 HMC-128 artefact | HMC-35 Δ +0.016 [−0.002, +0.033] (19 nights), HMC-128 Δ +0.039 [+0.018, +0.058] (13 nights) | no (the 35-Hz half is also positive), but the larger gain again sits in the 128-Hz half, as in W3 |
| K5 seeds | per-seed H1 estimates +0.005, +0.013, +0.004 | no |

## What fine-tuning did and didn't do (setting B, descriptive contrasts, same RE method)

| contrast | estimate | 95% CI | reading |
|---|---|---|---|
| FT − frozen tiny (alone) | **+0.027** | [+0.013, +0.041] | fine-tuning helps the encoder on its own, in every lab (+0.019 to +0.037) |
| FT+GBM − frozen+GBM | +0.004 | [−0.001, +0.008] | but on top of HAND, it adds almost nothing beyond what frozen UBM already added |
| frozen+GBM − GBM | +0.003 | [−0.017, +0.023] | frozen UBM adds nothing across labs (W3 replicated) |
| PERM-FT+GBM − GBM | −0.000 | [−0.009, +0.009] | |
| CNN+GBM − GBM | −0.001 | [−0.024, +0.022] | CNN helps HMC (+0.015), hurts SURREY (−0.019) |
| FT − GBM (alone) | −0.119 | [−0.163, −0.074] | the fine-tuned encoder alone is far below HAND |

Stack weights: in setting B the validation split gave the fine-tuned net a mean weight of 0.47 (never 0). Frozen
got 0.41, CNN 0.28 and PERM-FT 0.25. So the stack used the fine-tuned net heavily, and that weight didn't pay
off in new labs, except HMC.

## Secondary

### S1. Setting A (within lab, people held out; tiny)

| arm | pooled κ | BOAS | HMC | ZAN | SURREY |
|---|---|---|---|---|---|
| GBM-HAND | 0.671 ± 0.003 | 0.719 | 0.638 | 0.689 | 0.631 |
| frozen tiny | 0.533 | 0.579 | 0.515 | 0.514 | 0.526 |
| FT | 0.523 ± 0.009 | 0.541 | 0.502 | 0.538 | 0.504 |
| FT + GBM | 0.683 ± 0.004 | 0.738 | 0.653 | 0.693 | 0.638 |
| frozen + GBM | 0.682 ± 0.004 | 0.740 | 0.649 | 0.694 | 0.636 |
| CNN + GBM | 0.676 ± 0.006 | 0.729 | 0.640 | 0.693 | 0.636 |
| PERM-FT + GBM | 0.672 ± 0.003 | 0.725 | 0.636 | 0.687 | 0.631 |
| CNN | 0.482 ± 0.013 | | | | |
| PERM-FT | 0.359 ± 0.011 | | | | |

| contrast (RE over 4 labs) | estimate | 95% CI | p (one-sided) | Holm |
|---|---|---|---|---|
| H1 FT+GBM − GBM | +0.011 | [−0.000, +0.022] | 0.027 | 0.027 |
| H2 FT − PERM-FT | +0.163 | [+0.106, +0.221] | 0.001 | 0.004 |
| H3 FT − CNN | +0.042 | [+0.027, +0.056] | 0.002 | 0.004 |
| frozen+GBM − GBM | +0.007 | [−0.002, +0.016] | 0.04 | — |
| CNN+GBM − GBM | +0.006 | [+0.000, +0.011] | 0.02 | — |
| FT+GBM − frozen+GBM | +0.002 | [−0.001, +0.005] | 0.09 | — |
| FT − frozen (alone) | −0.015 | [−0.051, +0.022] | 0.85 | — |

Within a lab, the fine-tuned stack adds about +0.011, all 4 labs positive (BOAS +0.019, HMC +0.015, ZAN +0.003,
SURREY +0.007). That's the same size as W3's within-lab +0.011 and W5's +0.008. But the frozen encoder's stack
gets +0.007 and the scratch CNN's stack +0.006. Fine-tuning adds +0.002 over frozen, and fine-tuning alone is
slightly *worse* than frozen within a lab (fewer training nights, so it overfits). If the K2 rule were applied
here, it would fire: the CNN's stack gain, 0.0057, is above half of H1, 0.0054. Most of the within-lab "gain"
is ensembling with a second model of the raw signal, not something only fine-tuned UBM brings.

### S2. Per-stage F1, setting B (FT+GBM − GBM, pooled, night bootstrap)

W +0.013 [+0.005, +0.022] · **N1 +0.001 [−0.011, +0.013]** · N2 +0.000 [−0.009, +0.009] · N3 +0.002 [−0.005, +0.009] ·
**REM +0.007 [−0.002, +0.018]**. N1 and REM, the stages singled out in the brief, don't move significantly
(Holm over N1 and REM: both p > 0.1). As in W3, the only clear per-stage change is wake.

### S3. Lab identification (4 labs, chance 0.25, balanced accuracy)

| features | lab-ID |
|---|---|
| fine-tuned tiny tail (mean of the 4 setting-B fold models) | **0.838** (0.837-0.840) |
| frozen tiny token mean | 0.839 |
| HAND (390) | 0.748 |
| CNN features | 0.475 |
| PERM-FT features | 0.377 |
| frozen PERM tiny | 0.371 |

Fine-tuning on sleep labels didn't reduce UBM's lab fingerprint at all: 0.838 vs 0.839, still well above
HAND. The scratch CNN, trained on exactly the same windows and labels, carries far less lab identity. The lab
signal comes from pretraining, and one block of sleep-label fine-tuning doesn't wash it out.

### S4. Encoder size (setting B unless noted; xtiny 3 seeds, small seed 0 only, see D2)

| encoder (trainable params) | frozen probe | FT alone | frozen + GBM | FT + GBM | H1 FT+GBM − GBM (RE, HKSJ) | labs > 0 |
|---|---|---|---|---|---|---|
| xtiny (263k) | 0.520 | 0.501 ± 0.003 | 0.659 | 0.654 ± 0.004 | +0.006 [−0.015, +0.026], p 0.23 | 3/4 (BOAS +0.009, HMC +0.020, ZAN +0.002, SURREY −0.012) |
| **tiny (444k), primary** | 0.500 | 0.527 ± 0.006 | 0.652 | 0.655 ± 0.007 | +0.007 [−0.015, +0.029], p 0.20 | 2/4 |
| small (1.77M), 1 seed | 0.548 | 0.564 | 0.657 | 0.662 | +0.014 [−0.006, +0.033], p 0.054 | 3/4 (BOAS +0.026, HMC +0.025, ZAN +0.012, SURREY −0.003) |

GBM-HAND alone is 0.647 in every row. Setting A, xtiny: H1 +0.007 [+0.001, +0.013] (all four labs positive,
same within-lab ensembling pattern as tiny).

The cross-lab gain grows a little with encoder size (+0.006, +0.007, +0.014), and small is the closest any cell
came. Three cautions. It's one seed. It has no PERM or CNN twin. And the frozen small encoder's stack already
reaches 0.657, so fine-tuning small adds about +0.005 over frozen small (BOAS +0.011, HMC 0.000, ZAN +0.005,
SURREY +0.006), the same size as tiny's +0.004. Fine-tuned xtiny is *below* frozen xtiny on its own (0.501 vs
0.520): with only a 263k-parameter block to adapt, fine-tuning seems to trade general features for
lab-specific ones. Whatever size trend exists here mostly comes from the frozen encoder getting bigger, not from
fine-tuning.

## Weird things, ranked by danger

1. **HMC is again the only lab that gains, and the larger part sits in its 128-Hz recordings.** In W3 it was
   only HMC-128. Here HMC-35 is also positive but its CI touches 0. Dropping HMC leaves +0.001. Whatever makes
   HMC different isn't removed by the common 35-Hz low-pass, by fine-tuning, or by changing the encoder size.
2. **The stack gave the fine-tuned net weight ~0.5 based on the validation labs, and that didn't transfer.** The
   validation nights come from the training labs, so they reward lab-matched features. That's the right protocol
   (no held-out-lab data), but it means a stack can't tell "helps in my labs" from "helps anywhere".
3. **Fine-tuning helped across labs (+0.027 alone) but not within a lab (−0.015 alone).** Within a lab the
   training set is a third the size, so the 444k-parameter block overfits; across labs it has 3 labs of data.
   The FT-alone gain is real but small, and HAND swamps it.
4. **Lab-ID is unchanged by fine-tuning (0.838 vs 0.839).** This could be a ceiling of the linear probe on a
   192-d feature, but the CNN at 0.475 shows the probe can score low features low.
5. **Balanced-stage sampling.** Kappas weight N1 and N3 up relative to real nights. Every arm shares it, but
   absolute values aren't comparable with W3 or W5.
6. **The setting-B analysis was first run at 21:13, while setting A was still training (D1).** The final run uses
   the same code plus a stack-weight log; the primary block and kill tests are byte-identical between the two
   runs (checked).
7. **UBM-small looks best (+0.014, p 0.054) but ran one seed with no twins (D2),** and most of its edge is already
   in the frozen small encoder. Treat it as a hint about encoder size, not about fine-tuning.
