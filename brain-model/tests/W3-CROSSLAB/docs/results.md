# Results: W3 cross-lab human sleep

All numbers come from results/summary.json (primary, pre-registered) and results/explore_summary.json (exploratory, D5). 329 nights, 102,979 epochs. BOAS 100 nights, HMC 151, ZAN 58 (sub-51 excluded, truncated upload: D4), SURREY 20. Leave-one-lab-out (LOLO): every epoch is scored by a model that never saw its lab.

## Headline (pre-registered): NULL. UBM adds nothing to expert HAND across labs, and slightly hurts.

| arm | pooled κ (LOLO) | BOAS | HMC | ZAN | SURREY | macro-F1 |
|---|---|---|---|---|---|---|
| HAND (expert, tuned GBM) | **0.635** | 0.624 | 0.629 | 0.649 | 0.686 | 0.686 |
| UBM+HAND | 0.628 | 0.615 | 0.637 | 0.615 | 0.672 | 0.684 |
| UBM alone | 0.492 | 0.460 | 0.520 | 0.445 | 0.566 | 0.583 |
| PERM alone | 0.399 | 0.357 | 0.433 | 0.397 | 0.465 | 0.504 |
| PERM+HAND | 0.633 | 0.620 | 0.631 | 0.644 | 0.678 | 0.684 |
| UBMpc+HAND (secondary readout) | 0.629 | 0.611 | 0.638 | 0.620 | 0.687 | 0.685 |

Confirmatory tests (one-sided, Holm over 3):

| test | Δκ | 95% CI (night bootstrap) | p | p Holm | predicted |
|---|---|---|---|---|---|
| H1 UBM+HAND − HAND | **−0.007** | [−0.013, −0.001] | 0.98 | 1.0 | +0.015 |
| H2 UBM − HAND | −0.143 | [−0.155, −0.132] | 1.0 | 1.0 | −0.04 |
| H3 UBM − PERM | +0.092 | [+0.083, +0.102] | 0.0005 | 0.0015 | +0.18 |

- H1 fails. The CI lies entirely below zero: adding UBM made cross-lab staging slightly *worse*.
- Per held-out lab, Δ1 = BOAS −0.008 [−0.016, −0.001], **HMC +0.008** [−0.000, +0.017], ZAN −0.034 [−0.052, −0.017], SURREY −0.014 [−0.037, +0.012]. Positive in 1 of 4 labs (rule needed ≥3).
- H3 passes: UBM's features carry real sleep information over random weights. But alone they fall far short of HAND (κ 0.49 vs 0.64), and across labs UBM loses more than half of its home-turf edge over PERM (+0.18 within ds005555 in CHECK home-turf, +0.09 here).
- Secondary readout (per-channel token means): Δ = −0.006 [−0.012, +0.000]. No rescue.
- Per-stage F1 (UBM+HAND − HAND, Holm over 5): W **+0.011** [+0.004, +0.018] (p Holm 0.008), N1 +0.003 [−0.007, +0.012], N2 **−0.014** [−0.018, −0.010] (p Holm < 0.001), N3 −0.009 [−0.023, +0.005], REM +0.001 [−0.003, +0.006]. N1 and REM, the stages singled out in the brief, don't move. UBM trades a little N2 accuracy for a little wake accuracy.
- Predicted verdict was WEAK (Δ1 ≈ +0.015). The prediction was wrong in sign.

## Kill tests (pre-registered)

| test | result | rule outcome |
|---|---|---|
| K1 lab-ID balanced accuracy | **UBM 0.897 vs HAND 0.783** (PERM 0.442). N2 only: UBM 0.923 vs HAND 0.809 | **FLAG** (UBM ≥ HAND + 0.05). UBM encodes the lab more strongly than an expert HAND does. |
| K2 time of night | HAND+T 0.642 vs UBM+HAND+T 0.629: Δ_T = −0.013 [−0.019, −0.007]. Within nights: mean Δ −0.011, 40% of nights positive | Not applicable (H1 not significant). Time features help HAND (+0.007) more than they help UBM+HAND. |
| K3 PERM | PERM+HAND − HAND = −0.002 [−0.005, +0.001]. Δ1 − Δ_P = −0.005 [−0.011, +0.001] | UBM's effect is indistinguishable from adding random-weight features |
| K4 unfiltered | HAND_u 0.635, UBM_u+HAND_u 0.637: Δ_U = **+0.002** [−0.005, +0.008] | Sign differs from the filtered Δ1 (both near zero). HMC subgroups: 35-Hz recordings Δ1 −0.001 [−0.013, +0.012], **128-Hz recordings Δ1 +0.020** [+0.008, +0.031]. Difference CI [−0.037, −0.003]: **FLAG** |
| K5 shuffled-label null (200 reps, LDA) | real LDA: HAND 0.580, UBM+HAND 0.586, Δ_LDA +0.007. Null Δ mean −0.002, 95th pct +0.005, p_null 0.040. Null κ mean 0.02 | Passes at 0.05, but note the model-dependence (danger item 2) |

Verdict by the pre-registered rule: **NULL** (H1 not significant; CI below 0).

## Weird things, ranked by danger (could-be-silently-wrong first)

1. **The only lab-level gain sits in the HMC recordings that were originally low-passed at 128 Hz, and it survives our common 35 Hz filter.** HMC-128 Δ1 = +0.020 [+0.008, +0.031] vs HMC-35 −0.001. That's the one place UBM helped, so the HMC "positive lab" is really "positive in half of HMC". The 35 Hz low-pass should make the two sub-groups' EEG spectra look alike. A remaining difference points to something other than the pass band: hardware generation, the 1 Hz vs 0.2 Hz EMG high-pass (EMG isn't given to UBM), or a population difference between the two recording periods. We can't separate these here. Don't read the HMC gain as real.
2. **The sign of "UBM adds to HAND" depends on the classifier.** With fixed shrinkage-LDA (the null's model, on ≤100 epochs/night) UBM+HAND beats HAND by +0.007 (p_null 0.04). With the tuned GBM (primary) it loses by 0.007. LDA-HAND is much weaker (0.58 vs 0.635), so UBM fills gaps that a stronger non-linear model on HAND already closes. This also explains why CHECK home-turf (linear models) saw +0.041 within one lab. A "UBM adds to HAND" claim from a linear-only comparison would have been silently optimistic.
3. **UBM is a strong lab detector (K1 0.90 vs HAND 0.78, 4 labs, chance 0.25), and it identifies the lab even within N2.** That's the same signature the mouse W3 session saw (0.81). Leave-one-lab-out protects the primary test from it. Any within-lab UBM win, though, is exposed to it (see exploratory E-c).
4. **Filter on/off flips the sign of the (tiny) gain** (filtered −0.007, unfiltered +0.002). This is exactly the "cross-lab number that flips with small preprocessing changes" the CHECK preprocessing verdict warned about. Neither number is distinguishable from zero.
5. **The null κ is about 0.02, not 0.** Circular shifts keep each night's stage mix, and a model trained on other labs still picks up some stage-prevalence structure. That's small and harmless for the Δ null, but worth noting.
6. **Model-family choices.** Every HAND-containing arm picked GBM in every fold. UBM alone picked linear in 2 of 4 folds and PERM picked linear in 3 of 4. The comparison is GBM vs GBM wherever it counts.
7. Processor-input RMS after robust scaling is 0.75-0.83 in every lab (results/summary.json `proc_rms_by_lab`), so no lab's UBM input was mis-scaled.

## Exploratory (requested after pre-registration, D5; not part of the verdict rule)

Requested by the project owner via the parent session at 02:01 UTC. Logged as D5 and the code hashed before any primary result was seen. D7 and D8 are compute-saving changes made before any exploratory result. Labelled exploratory: these don't change the verdict rule.

### E-b. Level-free HANDz (within-night z-scored features only; absolute level removed)
| | pooled κ | BOAS | HMC | ZAN | SURREY |
|---|---|---|---|---|---|
| HANDz | 0.613 | 0.596 | 0.604 | 0.638 | 0.689 |
| UBM+HANDz | 0.606 | 0.584 | 0.626 | 0.581 | 0.672 |

Δ = −0.006 [−0.014, +0.001]. Per lab: BOAS −0.012, HMC +0.023 [+0.012, +0.034], ZAN −0.058, SURREY −0.017. **Unlike the mouse run, removing absolute level makes HAND *worse* across human labs** (0.613 vs 0.635). So the full HAND wasn't propped up by fragile amplitude features, and UBM doesn't win against the level-free version either. HMC is again the only lab where UBM helps.

### E-c. Within-lab (subject-held-out, 3-fold by night inside each lab) vs cross-lab (LOLO)
| comparison | within-lab Δκ | cross-lab Δκ | within − cross |
|---|---|---|---|
| UBM+HAND − HAND | **+0.011** [+0.007, +0.015] (κ 0.743 vs 0.732) | −0.007 [−0.013, −0.001] | **+0.018** [+0.012, +0.024] |
| UBM+HANDz − HANDz | **+0.023** [+0.016, +0.030] | −0.006 [−0.014, +0.002] | **+0.029** [+0.021, +0.037] |

Per lab, within (cross) for UBM+HAND − HAND: BOAS +0.014 (−0.008), HMC +0.017 (+0.008), ZAN −0.002 (−0.034), SURREY +0.007 (−0.014). **Human sleep shows the same pattern as the mice: UBM helps a little inside a lab and stops helping, or hurts, as soon as the lab changes.** The within-lab BOAS gain (+0.014) roughly reproduces the CHECK home-turf result on the same dataset (+0.041 with linear models and a weaker HAND).

### E-a. UBM-base encoder (subset: ≤60 epochs per night, one 8-s window, 19,740 epochs, all 329 nights)
| arm (subset, LOLO) | κ |
|---|---|
| HAND | 0.632 |
| UBM-small | 0.475 |
| UBM-base | 0.473 |
| PERM-base | 0.364 |
| UBM-small + HAND | 0.634 |
| UBM-base + HAND | 0.632 |
| PERM-base + HAND | 0.625 |

Base + HAND − HAND = **+0.000** [−0.007, +0.008]. Base − small = −0.002 [−0.011, +0.008]. Base − PERM-base = +0.109 [+0.096, +0.122]. Per-stage F1: base+HAND vs HAND is N1 0.336 vs 0.346 and REM 0.828 vs 0.827, so **the N1 improvement reported by the readout check doesn't carry over to cross-lab staging on top of HAND.** Attention pooling was not run: it needs a trained pooling head, and time ran out.

### E-d. Lab identification (same probe as K1, same subset)
UBM-base 0.883, UBM-small 0.896, HAND 0.783, **HANDz 0.400**, PERM-base 0.403 (chance 0.25). Both UBM sizes fingerprint the lab more strongly than expert HAND. The level-free HAND barely knows which lab it's in.

### What the exploratory block adds
UBM's small home-turf sleep edge is a within-lab effect. Across four independent labs it disappears with either encoder size, against both HAND variants. UBM's features carry the most lab identity of anything tested. That matches the mouse result, and it reads as features fitting each lab's own recording quirks rather than a portable picture of sleep.
