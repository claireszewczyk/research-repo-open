# W4 label efficiency: skeptic's demands, boring twins, premortem

Written before any EEG signal was read (only S3 listings and two events files were opened, to check labels exist).

## The claim under test

"When only a few people are labelled, frozen UBM features add more on top of strong level-free handcrafted features (HANDz) than they do when many people are labelled." This is the standard selling point of foundation models. Every past UBM test trained the probe on dozens of people, which is where HAND is known to catch up. Realistic effects from the home-turf scorecard are a few hundredths (UBM+HAND over HAND: +0.013 to +0.041 at full N).

## Skeptic's demands (what a hostile reviewer would require before believing a small-N gain)

1. **Hold out people, not windows.** Every test person is unseen in training, at every N. One dataset at a time (UBM's value does not survive lab changes, per W3 mouse).
2. **A fixed test set.** The same held-out people score every arm, every N and every draw, so curves are comparable and paired.
3. **Many draws of the training people.** With N = 1 the choice of person dominates. At least 20 draws per N (we use 40 for N ≤ 4), mean and CI reported, with a CI that also resamples the test people.
4. **No tuning that peeks.** Inner cross-validation with 1–2 people is meaningless, so the probe's regularisation is fixed in advance for every arm and every N. Sensitivity to that choice is reported (C = 0.01 and C = 1).
5. **Level-free HAND.** The W3 mouse "hit" was HAND's raw-amplitude features collapsing in one lab. HANDz (HAND z-scored per person-session) is the comparison arm for the primary test, not raw HAND.
6. **Scrambled-weight control on the same readout** (PERM, weights permuted within each tensor, seed 7 as in round 1), for both encoders, alone and added to HANDz.
7. **A dimensionality twin.** UBM+HANDz has hundreds more columns than HANDz. At small N, extra random-ish columns under L2 can act as a regulariser or as noise. A matched-dimension random-feature expansion of HANDz (RF-HANDz) must not reproduce the gain.
8. **Not one task.** A pooled gain driven by a single task is not a general label-efficiency property. Leave-one-task-out must survive.
9. **The label-efficiency shape itself.** A gain that is the same at N = all as at N = 1 is "UBM adds a bit", which the scorecard already showed. The new claim needs the small-N gain to exceed the full-N gain.
10. **Multiple comparisons.** Holm across the confirmatory family; a shuffled-label null with ≥ 200 reps on the primary.

## Boring twins (cheap explanations that would produce the same headline)

| Twin | How it would fake a small-N gain | Arm / check that catches it |
|---|---|---|
| T1 Regularisation by random projection | Any fixed nonlinear projection of the signal adds smooth, correlated columns that stabilise an L2 probe at N = 1–4 | PERM-base+HANDz and PERM-small+HANDz; kill test K1 |
| T2 More columns | Higher dimension changes the effective L2 strength at fixed C | RF-HANDz (HANDz + ReLU random features of HANDz, same width as UBM-base); kill test K2 |
| T3 Per-recording scaling | UBM's processor rescales each recording; raw HAND keeps gain and level, which vary across people and hurt at N = 1 | HANDz is the comparison arm; HAND vs HANDz reported |
| T4 One easy task | eyes open/closed is near ceiling (HAND AUC 0.975 at full N) and MI near chance; one task could carry the pooled mean | Leave-one-task-out (K3); per-task Holm tests |
| T5 Class-prior luck | At N = 1, a sleep subject lacking N3 or N1 gives degenerate probes; whichever arm is less hurt "wins" | Balanced class weights for every arm; draws are paired across arms, so the same person is used by every arm |
| T6 Recording identity in EO/EC | EO and EC are separate files (known_bad A), so per-file normalisation could leak or erase the label | HANDz is normalised per person (both files pooled), never per file; UBM is used as the scorecard used it (processor per file), and this is stated as a caveat |
| T7 Test-person luck | A fixed test set of 20 people can favour one arm | Hierarchical bootstrap over test people and draws |

## Premortem: "it is three weeks later and this result turned out to be wrong. Why?"

1. **Kappa at N = 1 is dominated by missing classes.** Fix: balanced weights, paired draws, also report balanced accuracy for sleep.
2. **The fixed C favoured one arm.** UBM+HANDz is wider than HANDz, so the same C means a different effective penalty. Fix: RF-HANDz twin at matched width, plus C sensitivity (0.01, 1) as a STRONG requirement.
3. **PERM did just as well.** Then the gain is "a random conv net helps regularise", not pretrained knowledge. Fix: kill test K1.
4. **The test set was too small to see a few hundredths.** Fix: power estimate below; 40 draws at N ≤ 4; pooled primary across three tasks.
5. **A pipeline bug leaked labels** (e.g. z-scoring per file in EO/EC, or windows overlapping across train and test). Fix: per-person z-scoring only; test and pool are disjoint person sets, asserted in code; shuffled-label null must sit at chance.
6. **Base encoder ran out of time.** Fix: pre-registered fallback: primary uses UBM-small if base embeddings are not complete for all three tasks; logged as a deviation before results.
7. **Machine restart corrupted caches.** Fix: one fresh process per person, atomic writes, resumable driver.

## Kill tests (pre-registered; any one firing on a passing primary makes the verdict KILLED)

- **K1 PERM.** PERM-base+HANDz recovers ≥ 50% of the UBM-base+HANDz gain over HANDz (AULC, N ≤ 4, pooled), or UBM-base+HANDz does not beat PERM-base+HANDz (Holm p ≥ 0.05).
- **K2 dimensionality.** RF-HANDz recovers ≥ 50% of the gain, or UBM-base+HANDz does not beat RF-HANDz (Holm p ≥ 0.05).
- **K3 single task.** Dropping any one task leaves a mean Δ AULC ≤ 0 over the remaining two.
