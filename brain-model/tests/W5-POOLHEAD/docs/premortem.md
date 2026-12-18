# W5 trained head cross-lab sleep: skeptic's demands, boring twins, premortem

Written 2026-12-17 ~11:50 UTC, before any feature was cached and before any head was trained. Hashed with the pre-registration.

## Why this test exists
W3 cross-lab sleep (NULL) averaged frozen UBM tokens and put a GBM/linear probe on top: UBM+HAND 0.628 vs tuned GBM-HAND 0.635 leave-one-lab-out (LOLO). UBM fingerprints the lab (0.88-0.90 balanced accuracy) and only helps within a lab. W3's verdict named one setup change still untried: a **trained pooling head**, tested LOLO. This test trains a small attention-pooling head over UBM-base's token sequence (encoder frozen, CPU), with and without a gradient-reversal lab adversary, and stacks it with tuned GBM-HAND.

## What a skeptical reviewer demands (and how it's handled)
1. **"A neural head vs a linear probe" is not a fair fight.** A matched MLP head on HAND features (about the same number of parameters, same training loop, same adversary, same stacking) is a confirmatory comparison (H3) and a kill test.
2. **Stacking any extra model on GBM-HAND can add a little.** Every head (UBM, PERM, HAND-MLP) is stacked the same way with the same GBM-HAND. The primary Δ must beat both the PERM-token stack (H2) and the HAND-MLP stack (H3).
3. **The adversary weight must not be tuned on the test lab.** λ is picked from a fixed grid by inner leave-one-lab-out over the three training labs only.
4. **Early stopping must not see the test lab.** It uses a validation split of training-lab nights (20% per lab).
5. **Four labs is a tiny sample of labs.** The primary is a random-effects summary over the four held-out labs with Hartung-Knapp (t, 3 df) intervals, which are wide on purpose. Pooled kappa is reported too.
6. **Training noise.** Three seeds per configuration; the primary averages their probabilities, and a sign flip across seeds is flagged.
7. **Chance.** A 100-rep shuffled-label null on a reduced head (labels circularly shifted within each training night).
8. **Multiplicity.** Holm over the three confirmatory tests.

## What an artefact-hunting signal engineer demands
1. **Lab fingerprints.** The head's pooled representation is probed for lab identity, with and without the adversary. LOLO already makes lab-specific priors useless on the held-out lab.
2. **HMC's mixed hardware filters** (W3's top danger item: the only gain was in HMC recordings originally low-passed at 128 Hz). HMC-35 and HMC-128 are reported separately, and a kill test asks whether the gain survives without HMC-128.
3. **Filter differences between labs.** The common 35 Hz low-pass (W3's primary pipeline) is applied before the processor and to HAND.
4. **Night-level scaling.** Each night goes through the processor as its own recording (W3), so whole-night robust scaling is identical in kind across labs.
5. **Stage mix changes kappa.** Epochs are subsampled per night in proportion to the night's own stage mix (stratified, proportional), so kappa stays on the natural mix and is comparable with W3.

## Boring twins
| twin | what it says | how it's ruled out |
|---|---|---|
| T1 spectral power | the head re-learns band power HAND already has | primary is head **stacked on** tuned GBM-HAND; any gain is beyond HAND |
| T2 ensembling | any second model stacked on GBM-HAND adds a bit | H3/K2: the HAND-MLP head stacked the same way must gain less (CI of the difference excludes 0) |
| T3 trainable capacity | a trained head on random features does as well | H2/K1: same head and adversary on PERM-base tokens |
| T4 lab fingerprint | the head learns lab quirks that happen to align with stage priors | LOLO; adversary; lab-ID probe of the pooled representation |
| T5 HMC-128 hardware | the gain is a property of one HMC recording period | K3: random-effects Δ over BOAS, ZAN, SURREY and HMC-35 only must stay > 0 |
| T6 classifier choice | the sign depends on GBM vs logistic HAND, or on the stacker | K4: logistic HAND in both arms; equal-weight averaging instead of a learned stacker |
| T7 one lab | one held-out lab carries the summary | K5: every leave-one-lab-out random-effects mean must stay > 0 |
| T8 chance / seed | a lucky split or seed | 100-rep null, 3 seeds, night bootstrap |

## Premortem: "it's six months from now and this result turned out to be wrong. Why?"
1. **The head overfits the validation split.** Early stopping and the stacker both use the same validation nights, so the stacker may trust the head slightly too much. *Mitigation:* identical for every head including HAND-MLP and PERM, so the comparisons stay fair. Logged as a known optimism.
2. **The adversary removes lab information that is also stage information** (for example, scorer conventions), so the adversarial head is weaker. *Mitigation:* the non-adversarial head is reported; λ is chosen by inner LOLO, which rewards lab-portable accuracy.
3. **GRL training is unstable on CPU with few labs** (three training labs = a three-way lab classifier). *Mitigation:* Ganin ramp on λ, gradient clipping, three seeds.
4. **The GBM-HAND inside the stack is trained on 80% of the training nights**, the baseline on 100%. This handicaps the stack slightly (conservative).
5. **Subsampling to ≤120 epochs per night loses rare-stage epochs.** Proportional allocation with a minimum of one epoch per present stage keeps every stage represented.
6. **HMC sub-group imbalance**: HMC-128 might be a large share of HMC. Reported.
7. **The random-effects CI with 4 labs is so wide that a real +0.01 cannot pass.** That's accepted: the question is whether a cross-lab gain is clear, and W3's pooled CI was tight around −0.007. Pooled kappa with night bootstrap is also reported, as a secondary.
8. **Memory.** Tokens are float16 memmaps, one fresh process per night for the build, and each (arm, fold, seed) fit is checkpointed so an OOM restart resumes.

## Kill tests (fixed; details in the pre-registration §7)
- K1 PERM-token head matches UBM (H2 fails).
- K2 HAND-MLP head matches UBM (H3's CI includes 0).
- K3 gain only in HMC-128 recordings.
- K4 sign flips with classifier choice (logistic HAND, or averaging instead of a learned stacker).
- K5 one held-out lab carries it.
- K6 shuffled-label null p ≥ 0.05.
