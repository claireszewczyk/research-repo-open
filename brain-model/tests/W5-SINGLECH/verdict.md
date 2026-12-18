# Verdict

**NULL, and the mechanism ran the wrong way.** Removing EOG, EMG and every other channel did *not* make room for frozen UBM. It made UBM less useful.

**The test.** On one frontal EEG channel (F4-M1, no EOG or EMG anywhere), with every arm given the same ±2-epoch context and the same label-free per-night z-scoring, UBMz-base+HANDz vs HANDz was:
- **ds007181** (59 nights): **−0.031 kappa** (95% CI −0.048 to −0.014). Only 27% of nights improved.
- **Surrey** (19 nights): **+0.001** (CI −0.028 to +0.030; Holm p = 0.91; shuffled-label null p = 0.45, 200 reps).

**The mechanism test (S1), A versus C.** In the full montage with EOG/EMG (condition C), the same contrast was +0.011 (ds007181) and +0.057 (Surrey). So the gain was *smaller* with one channel than with everything, by −0.042 [−0.065, −0.021] and −0.055 [−0.082, −0.031].

**The other channels.**
- **C4 alone:** worse still (−0.038 and −0.017). The eye-movement-leakage kill is moot, since there is no frontal gain to explain.
- **BOAS headband** (AF7, 60 people; bonus): +0.002 [−0.021, +0.026].

**What does hold.** UBM's learned weights carry real sleep information: UBMz always beats its scrambled twin (+0.068 and +0.088 on top of HANDz in A, Holm p = 0.004). And on the headband, UBMz alone roughly matches the 41 expert features (0.667 vs 0.673 kappa).

**The honest reading.** On a single channel, UBM re-describes what spindle, slow-wave, band-power and entropy features already capture, and its 3,840 extra columns cost more than they add. Where UBM does add a little is with more channels, which fits a model that was trained on montages. So the W4 story ("UBM is rediscovering EOG/EMG, so take them away and UBM will shine") is not supported.

**Two caveats.**
- The ds007181 shuffled-label null got only 11 of 200 reps (compute, D4); all 11 lie above the observed −0.031. It cannot change the verdict, because that dataset's point estimate is negative.
- Kappa is on W4's stage-balanced sample (≤ 40 epochs per stage per night), not on natural nights.

**Another round?** No. Single-channel and wearable sleep was UBM's most plausible home turf after W4, and it lost there in two labs and tied on a real headband. The one thread left is the *opposite* direction: a small multi-channel gain that scrambled weights partly share. It belongs, at most, as an arm in someone else's montage-based sleep test, not as a new round.
