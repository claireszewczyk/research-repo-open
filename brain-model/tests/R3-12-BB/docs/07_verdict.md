# Verdict: NULL (by the pre-registered rule)

**In plain words.** We asked whether a brain-signal AI model (UBM), shown only the first 3 seconds of an earthquake's P wave on one kind of seismometer (broadband), helps estimate the size of earthquakes of magnitude 3 and above beyond what seismologists' standard measurements already give. We set the bar in advance: at least 0.05 magnitude units better, clearly above zero, in both Northern and Southern California, tested separately on stations and days the model had never seen. Southern California passed easily (0.094 better, and it held up against every check). Northern California came close but missed the bar (0.044, with an uncertainty range of 0.031 to 0.055), and its gain shrank to 0.016 when we compared only recordings with similar noise levels. A test that has to pass in both places and passes in one is a fail, so the verdict is **NULL**. The effect is real in the sense that it is not chance: a shuffled-label control never came close to it, and scrambled model weights did clearly worse. It is also not just a disguised loudness measure: adding loudness-ratio features to the standard set cut UBM's advantage by about a third in the north and more than half in the south, but did not remove it. **So is the earthquake thread alive or dead? It is not dead, but it has not earned a pass.** This was the clean retest R3-12 asked for, and the answer is "a modest, real improvement that replicates strongly in one network and only weakly in the other". It is still not a discovery. Non-commercial research only; nothing here supports any operational early-warning use.

## Scorecard

| | NC broadband | SC broadband |
|---|---|---|
| H1: M>=3 gain over HAND_BASE (bar 0.05, CI excl. 0) | +0.044 [0.031, 0.055]: **fail** | +0.094 [0.085, 0.105]: pass |
| K1 | **triggered -> NULL** | - |
| K2: gain over HAND_FULL (ratio features) | +0.032 [0.020, 0.041]: survives | +0.039 [0.033, 0.046]: survives |
| K3: SNR-matched refits, M>=3 | +0.016 [0.006, 0.025]: **below 0.025, would kill** | +0.065: survives |
| K4: UBM vs PERM, M>=3 | UBM better by 0.033: not triggered | UBM better by 0.058: not triggered |
| K5: NC -> SC transfer, M>=3 | +0.026 [0.019, 0.034]: transfers | |
| Shuffled null | p = 0.005 | p = 0.005 |

## What this changes from R3-12

- R3-12's worry that the gain was an instrument artefact is answered: with broadband HH only, and 32-37x more data than R3-12's broadband check, the gain does not vanish. It is larger in SC (0.094) than R3-12's short-period M>=3 number (0.072).
- R3-12's worry that UBM is "a scale-free amplitude proxy" is partly confirmed: UBM features predict SNR and band-wise SNR with R^2 about 0.9, and explicit ratio features recover a third (NC) to more than half (SC) of the gain. About 0.03-0.04 magnitude units remain beyond them.
- Two NC warning signs: the gain mostly disappears within SNR tertiles, and within NC's single-scale ML subset (small, 1,417 traces) UBM adds nothing. Without the magnitude-type covariate, the NC gain doubles (0.098), so some of UBM's NC contribution overlaps with catalogue information about event size.

## If anyone wants to push it (not done here)

A third test would be worth running only if it is cheap and decisive: SC trained and tested on other years (e.g. 2012-2013), and NC restricted to one magnitude scale with enough M>=3 events (several more NC years of ML events). Pre-register the same bar. If NC ML-only still shows nothing, close the thread.
