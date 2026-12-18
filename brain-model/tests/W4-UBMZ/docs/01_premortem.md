# W4 UBMz sleep confirmation: skeptic's demands, boring twins, premortem

Written 2026-12-17, before any analysis (see `preregistration.md`).

## The claim under test

From W4 label efficiency (post hoc, ds005555 only): z-scoring each night's UBM-base token-mean embedding (subtract that night's mean, divide by its per-dimension SD) and adding it to HANDz raised 5-stage sleep kappa (+0.049 small-N AULC; the gain was larger at full N), and the scrambled-weight twin (PERMz) did not get the same gain. The story is that z-scoring strips the person-and-recording fingerprint and keeps UBM's within-night sleep dynamics.

## Skeptic's demands

1. **New data.** Not ds005555. At least two adult PSG datasets with expert 5-stage labels, from different labs, each analysed on its own with subjects held out. → ds007181 (Chongqing; 3-scorer majority vote, AASM; 59 nights) and ds005207 Surrey (AASM; 19 PSG nights). No pooling across labs.
2. **Same recipe, fixed in advance.** Same channels (F3 F4 C3 C4 O1 O2), same 16-s centred segment, same two 8-s UBM windows averaged, token mean, same HAND, same per-night z-score code, same probe (C = 0.1, balanced, standardised logistic regression), same ≤40-epochs-per-stage sampling. No tuning.
3. **A stronger baseline than raw HAND.** The comparator is HANDz, z-scored with the same statistics as UBMz. UBM has never beaten HANDz cleanly outside sleep.
4. **Stage-mix leak.** W4's z-score statistics came from the scored epochs. Those were picked using the labels (≤40 per stage), so the statistics know the night's stage mix, and in deployment you could not choose them that way. A confirmation must show the gain survives when the statistics come from data that does not depend on the labels or on the rest of the night: the **first hour** of each record. Whole-night evenly spaced statistics, which are label-free but still see the night's natural stage mix, are reported as a middle case.
5. **Scrambled-weight twin under the same normalisation** (PERMz-base). If z-scoring random-weight features gives most of the gain, it is the normalisation plus extra width, not UBM.
6. **Not one or two people.** Per-night gains must be spread out; dropping the two biggest gainers must not erase the result.
7. **Not eye or muscle leakage.** Frontal and occipital EEG carry eye movements (REM) and muscle (wake). If adding EOG/EMG features to HANDz absorbs UBMz's gain, UBM is reading eye and muscle activity that a PSG already has on its own channels.
8. **A shuffled-label null** that shows the pipeline gives about 0 when there is nothing to find (200 reps).
9. **Power for realistic effects** (+0.02 kappa), and nulls reported in the headline.

## Boring twins (what a gain could really be)

| boring explanation | twin / test |
|---|---|
| Any per-night normalisation of any wide block helps | PERMz-base(+HANDz): same z-score, same width, scrambled weights (K1) |
| z-score stats encode the stage mix (selection by label) | z-score from the first hour only (K3); whole night evenly spaced (secondary) |
| UBM reads EOG/EMG contamination | HANDz+EXGz vs UBMz-base+HANDz+EXGz (K4); EXGz alone |
| A couple of odd nights drive it | drop the 2 biggest per-night gainers (K2); share of nights with Δ > 0 |
| It is UBM, not z-scoring | UBMz vs UBM, alone and with HANDz (S1) |
| Width alone | PERMz twin matches width exactly |
| Lab fingerprint | within-lab analysis only; bonus cross-lab + lab-ID |

## Premortem: "it is six months later and this result was wrong — why?"

1. **The first-hour statistics are badly matched to the rest of the night.** The first hour is mostly wake and N1/N2. Z-scoring N3 or REM epochs with those statistics may give extreme values. Then UBMz_hour may look bad because of a bad normaliser, not because the effect was a leak. Mitigation: I report HANDz_hour too (it gets hurt the same way), so the contrast is like-for-like, and the whole-night evenly spaced variant sits in the middle. The rule stays as the user set it: if the first-hour version loses the gain, call it KILLED, whatever the reason.
2. **Surrey is small (19 nights)**, so a real +0.02 could fail there. That would be NULL, not a disproof. Power is stated below.
3. **ds007181 has patients** (zoster-associated neuralgia, 27 of 59) whose sleep may be fragmented. This is staging, not diagnosis; group is not used.
4. **Different sampling and filtering.** Surrey EEG is 128 Hz natively, so the gamma features and anything above 45 Hz differ by lab. This is irrelevant within a lab.
5. **W4's 50/60 Hz notch vs a 50 Hz grid** (China, UK): the notch is applied the same way for everyone.
6. **Winner's curse.** W4's +0.049 was chosen after looking at many contrasts. Expect shrinkage. Prediction: about +0.025.
7. **Surrey alignment.** The scoring starts 19 s before the PSG file. I aligned from the profile timestamps against the EDF start time. I checked this once (onsets at 11 s, counts match the BIDS file); a misalignment would hurt every arm equally.
8. **Processor per-recording scaling** may already remove most of the level fingerprint, leaving little for z-scoring to add.

## Kill tests (rules in `preregistration.md` §7)

- K1 PERMz matches UBMz.
- K2 the gain comes from one or two nights.
- K3 **leak: the first-hour z-score loses the gain** (main kill).
- K4 EOG/EMG absorbs the gain.
