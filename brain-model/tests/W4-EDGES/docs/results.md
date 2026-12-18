# Results: W4 sleep at the edges of life

Every number here comes from `results/summary.json`, `results/arms_table.csv`, `results/tests.csv`, `results/young_sub.json` and `results/exploratory_*`. Persons are held out in every score. Kappa is Cohen's kappa on pooled out-of-fold predictions over class-capped samples (up to 30 epochs per class per night).

## Headline

**WEAK.**
- Frozen UBM-base adds to z-scored expert sleep features in both older-adult datasets, and the pre-registered primary test passes after Holm in both.
- No kill test fires.
- The gain is no bigger in older adults than in younger adults from the same lab, so the "age edge" idea isn't supported.
- Against a stronger handcrafted baseline that keeps both raw and z-scored features (exploratory), UBM adds about +0.03 kappa in older adults, young adults and the ds007181 group alike, and +0.01 in the mid-age group.
- The infant/child arm is BLOCKED for lack of reachable labelled data.

## Data actually used

| Group | Dataset | People | Nights | Ages | Sampled epochs (W/N1/N2/N3/R) |
|---|---|---|---|---|---|
| OLD-Z | ds007181 | 22 | 22 | 65-70 | 971 / 647 / 660 / 569 / 604 |
| OLD-B | ds005555 BOAS | 12 | 27 | 65-82 | 1560 / 756 / 810 / 154 / 789 |
| YOUNG-B | ds005555 BOAS | 32 | 32 | 18-34 | 1710 / 768 / 960 / 707 / 960 |
| MID-Z | ds007181 | 37 | 37 | 44-64 | 1498 / 1110 / 1110 / 1031 / 1077 |

## Primary test (stage5 kappa, B+HANDz vs HANDz)

| | OLD-Z | OLD-B |
|---|---|---|
| κ HANDz | 0.620 | 0.644 |
| κ B+HANDz | 0.644 | 0.703 |
| Δ | +0.024 | +0.059 |
| Person-bootstrap 95% CI | −0.008 to +0.057 | +0.019 to +0.105 |
| UBM-shuffle permutation p (200 reps) | 0.005 (null mean −0.033, max below Δ) | 0.005 (null mean −0.017) |
| Holm p (m = 2) | 0.010 | 0.010 |
| Label-shuffle null, κ B+HANDz (200 reps) | mean −0.001, max 0.026, p 0.005 | mean 0.006, max 0.028, p 0.005 |
| Predicted Δ | +0.02 | +0.02 |

A caution about the permutation p. Shuffling UBM rows adds pure noise dimensions, and that pushes the null mean below zero. So the permutation test only shows that UBM carries real stage information on top of HANDz. Whether the gain holds up across new people is better judged by the bootstrap CI. For OLD-Z that CI crosses zero (bootstrap p 0.078).

## Kill tests

| Test | OLD-Z | OLD-B | Fires? |
|---|---|---|---|
| K1 PERM. Δ for B-PERM+HANDz vs HANDz (fires if ≥ Δ − 0.01) | −0.011 | +0.016 | No / No |
| K2 amplitude. Δ over raw HAND (B+HAND vs HAND) | +0.034 | +0.062 | |
| K2. HANDz minus HAND | +0.020 | +0.032 | |
| K2. B+HANDz over best of HAND or HANDz | +0.024 | +0.059 | No / No |
| K3 EOG/EMG. Δ with EXGz on both sides (fires if < Δ/2) | +0.016 | +0.065 | No / No |
| K3. EXGz-only κ | 0.621 | 0.545 | |
| K4 concentration. Δ after dropping the 2 most favourable people | +0.008 | +0.034 | No / No |
| K4. Share of people with per-person Δ > 0 | 55% | 75% | |
| K4. Leave-one-person-out Δ range | +0.014 to +0.030 | +0.042 to +0.071 | |
| K5 infant movement | N/A | N/A | Infant arm BLOCKED |
| K6 time of night. Δ with hours-since-start and hours-since-onset on both sides (fires if < Δ/2) | +0.016 | +0.061 | No / No |

OLD-Z passes K3 and K6 only narrowly (+0.016 against a bar of +0.012). Its EOG/EMG-only model scores as well as HANDz (0.621 vs 0.620). That's likely because the mastoid-referenced EOG in this cohort picks up a lot of frontal EEG.

## Age-edge contrast (S1, secondary)

| Contrast | Δ old | Δ reference | Old minus reference | 95% CI |
|---|---|---|---|---|
| BOAS, 65+ vs 18-34 (32 people) | +0.059 | +0.026 | +0.033 | −0.016 to +0.085 |
| ds007181, 65-70 vs 44-64 (37 people) | +0.024 | +0.010 | +0.015 | −0.021 to +0.054 |

Size-matched check. Across 20 random 12-person subsamples of YOUNG-B, run the same way as OLD-B (6 folds), Δ had a mean of +0.038, a median of +0.040 and an SD of 0.030, with a range of −0.025 to +0.101. OLD-B's +0.059 sits at the 75th percentile of that young distribution. Neither CI excludes zero, and the size-matched young subsamples gain about as much. The pre-registered STRONG condition on the age edge fails.

## Where the OLD-B gain comes from (exploratory, added after seeing results, see D10)

Per-stage F1 for B+HANDz minus HANDz.

| Group | W | N1 | N2 | N3 | R |
|---|---|---|---|---|---|
| OLD-Z | +0.039 | +0.012 | +0.022 | +0.012 | +0.006 |
| OLD-B | +0.040 | +0.034 | +0.030 | **+0.276** | +0.027 |
| YOUNG-B | +0.029 | +0.026 | −0.002 | +0.001 | +0.028 |
| MID-Z | +0.036 | −0.017 | −0.012 | +0.005 | +0.006 |

N3 in OLD-B is scarce and lopsided. Only 154 sampled epochs come from 6 of the 12 people, and 124 of those epochs come from 2 people (bo93 and bo96).
- For those two, raw HAND found every N3 epoch (recall 1.00).
- Per-night z-scoring (HANDz) dropped their N3 recall to 0.43 and 0.66, because z-scoring removes the absolute slow-wave amplitude that defines N3.
- UBM gave it back (0.90 and 1.00).

This is the W3 mouse lesson in reverse. Here it's the z-scoring that hurts, and UBM partly compensates. With true-N3 epochs left out, Δ is +0.043 (OLD-B), +0.038 (OLD-Z), +0.035 (YOUNG-B) and +0.008 (MID-Z).

Boring-twin baseline that keeps both raw and z-scored HAND (HAND+HANDz):

| Group | κ HAND+HANDz | κ B+HAND+HANDz | Δ | 95% CI |
|---|---|---|---|---|
| OLD-Z | 0.619 | 0.647 | +0.028 | +0.006 to +0.049 |
| OLD-B | 0.678 | 0.710 | +0.032 | +0.006 to +0.056 |
| YOUNG-B | 0.737 | 0.763 | +0.026 | +0.004 to +0.048 |
| MID-Z | 0.660 | 0.669 | +0.009 | −0.009 to +0.025 |

Against this baseline OLD-B's gain halves, and the older and young groups line up at about +0.03. That matches the CHECK home-turf sleep gain (+0.037), so it looks like the ordinary sleep gain rather than anything specific to age.

## Secondary tasks in older adults (S3, Holm over 4)

| Task | Group | HANDz | B+HANDz | ΔAUC (95% CI) | PERM ΔAUC | Holm p |
|---|---|---|---|---|---|---|
| N1 vs rest | OLD-Z | 0.760 | 0.775 | +0.015 (−0.003 to +0.034) | −0.014 | 0.054 |
| N1 vs rest | OLD-B | 0.773 | 0.849 | +0.076 (+0.049 to +0.107) | +0.024 | <0.001 |
| WASO wake vs sleep | OLD-Z | 0.932 | 0.948 | +0.017 (+0.006 to +0.028) | +0.003 | <0.001 |
| WASO wake vs sleep | OLD-B | 0.933 | 0.963 | +0.030 (+0.021 to +0.040) | +0.018 | <0.001 |

- In OLD-B the N1 gain is large, and PERM explains only a third of it.
- In OLD-B, PERM gets more than half of the WASO gain, so most of that is architecture, not learned weights.
- In both datasets, the EOG/EMG features add more to N1 than UBM does: OLD-Z HANDz+EXGz scores 0.819, against 0.775 for B+HANDz.

## UBM-small vs base (S2)

| Contrast | OLD-Z | OLD-B | YOUNG-B | MID-Z |
|---|---|---|---|---|
| κ B+HANDz minus κ S+HANDz | +0.013 (−0.005 to +0.029) | +0.008 (−0.020 to +0.033) | +0.009 (−0.010 to +0.027) | −0.001 (−0.014 to +0.012) |
| κ B minus κ S (alone) | +0.002 | +0.028 | +0.033 | +0.013 |
| κ S minus κ S-PERM | +0.109 | +0.136 | | |
| κ B minus κ B-PERM | +0.126 | +0.163 | | |

Base is a little better than small alone, and the difference mostly disappears once HANDz is added.

## Full arm table (stage5 kappa)

| Arm | OLD-Z | OLD-B | YOUNG-B | MID-Z |
|---|---|---|---|---|
| HAND | 0.600 | 0.611 | 0.670 | 0.617 |
| HANDz | 0.620 | 0.644 | 0.736 | 0.652 |
| S | 0.601 | 0.640 | 0.708 | 0.600 |
| B | 0.603 | 0.669 | 0.741 | 0.613 |
| S-PERM | 0.493 | 0.505 | | |
| B-PERM | 0.477 | 0.506 | | |
| S+HANDz | 0.631 | 0.694 | 0.753 | 0.663 |
| B+HANDz | 0.644 | 0.703 | 0.762 | 0.662 |
| S-PERM+HANDz | 0.614 | 0.650 | 0.730 | 0.647 |
| B-PERM+HANDz | 0.608 | 0.659 | 0.715 | 0.638 |
| B+HAND | 0.634 | 0.674 | | |
| EXGz | 0.621 | 0.545 | | |
| HANDz+EXGz | 0.660 | 0.669 | | |
| B+HANDz+EXGz | 0.676 | 0.734 | | |
| HANDz+T | 0.633 | 0.646 | | |
| B+HANDz+T | 0.649 | 0.707 | | |

N1 and WASO AUCs for every arm are in `results/arms_table.csv`.

## Predictions vs outcome

- **Δ:** I predicted +0.02 for both datasets. The result was +0.024 (OLD-Z) and +0.059 (OLD-B), and the OLD-B figure halves against the HAND+HANDz twin.
- **Age-edge excess:** I predicted about 0. The result was positive but inside the noise.
- **Base over small:** I predicted about +0.01. The result was +0.008 to +0.013.
- **κ levels:** I predicted about 0.62 to 0.64 for older adults. They came out at 0.62 to 0.70. Young HANDz (0.736) ran higher than predicted (0.69).
- **Verdict:** I predicted NULL as most likely. The result is WEAK.

## Limitations

- **Small samples.** There are 12 and 22 older people, and the size-matched young subsamples show an SD of 0.03 for Δ at n = 12.
- **Class-capped sampling.** Kappa is computed on a class-capped sample, not natural nights.
- **C at the grid edge.** C often landed at the bottom of the grid (1e-3) for base arms, so slightly stronger regularisation might shift the numbers a little. It does so for every UBM arm alike.
- **Clinical cohort.** ds007181 includes zoster-neuralgia patients. Δ was +0.027 in its 12 controls and +0.021 in its 10 patients, and no claim is made about either group.
- **Montage differences.** The ds007181 recordings were downsampled 1024 → 256 Hz before processing (D6). Four BOAS older people had EOGL instead of EOG (D8, EXG only).
- **Infants and children untested.** Infant and child sleep, the more interesting edge, couldn't be tested here.

## Exploratory UBMz arm (D11, added at the parent session's request after the primary results)

UBM-base embeddings are z-scored per night over that night's sampled epochs (UBMz), then combined with HANDz. PERMz is the same thing with permuted weights. Person-bootstrap 95% CIs.

| Contrast | OLD-Z | OLD-B | YOUNG-B | MID-Z |
|---|---|---|---|---|
| UBMz+HANDz vs HANDz | +0.017 (−0.007 to +0.039) | **+0.105** (+0.081 to +0.134) | +0.048 (+0.029 to +0.067) | +0.032 (+0.014 to +0.049) |
| PERMz+HANDz vs HANDz | −0.022 | +0.018 | −0.016 | −0.009 |
| UBMz+HANDz vs UBM+HANDz (raw) | −0.008 | +0.047 | +0.022 | +0.023 |
| UBMz+HAND+HANDz vs HAND+HANDz | +0.031 | +0.080 | +0.050 | +0.026 |

Age-edge contrast with UBMz:
- BOAS old minus young is +0.058 (CI +0.025 to +0.094).
- ds007181 old minus mid is −0.016 (CI −0.046 to +0.012).

In BOAS-old the UBMz gain is spread across stages (F1 W +0.078, N1 +0.108, N2 +0.034, N3 +0.202, R +0.064), so it isn't only the two-person N3 story.

What this means:
- Z-scoring UBM per night helps in three of the four groups, and PERMz doesn't, so this repeats the label-efficiency finding.
- On the age edge the two labs disagree. BOAS shows a clearly bigger gain in older adults, while ds007181 shows a slightly smaller one. With the two labs pointing in opposite directions, a post-hoc arm and only 12 BOAS older people, this can't support an age-edge claim. The verdict stays WEAK.
- One caveat for UBMz. It is z-scored over class-capped samples, so a night's mean depends a little on which stages it has. The PERMz twin has the same leak and gains little, which argues against leakage as the main driver.
- If anything here is worth a pre-registered follow-up, it's UBMz on BOAS older adults. It should be tested against an independent older-adult set of reasonable size, such as NSRR MrOS/SOF/SHHS.
