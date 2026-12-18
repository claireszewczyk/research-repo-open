# Verdict: CLOSED

**In plain words.** We asked one last time whether a brain-signal AI model (UBM), shown only the first 3 seconds of an earthquake's P wave on a broadband seismometer, tells us something about the size of magnitude 3+ earthquakes that seismologists' own measurements miss. This time the test was the strict version, fixed in writing before any data was downloaded. UBM had to beat a standard set of measurements that already includes loudness-ratio and frequency-shape features, by at least 0.05 magnitude units. It also had to do this when only recordings with similar noise levels were compared, on stations and days it had never seen, in Northern and Southern California separately, using years of data that neither earlier run had touched. It fell short in both places. In Northern California the gain was 0.016 (uncertainty range 0.007 to 0.024). In Southern California it was 0.042 (0.037 to 0.048). Both gains are real, in that they're above zero, they beat a shuffled-label control and they beat a scrambled copy of the model. Both are smaller than the bar we set. So the earthquake thread is closed. UBM picks up a small, repeatable amount of extra size information, mostly in Southern California, but it isn't the discovery-sized effect this project was looking for, and in Northern California most of it goes away once noise level and loudness ratios are accounted for. This is non-commercial research only and supports no operational early-warning use.

## Scorecard

| | NC broadband (2012, 2013, 2015, 2020) | SC broadband (2010) |
|---|---|---|
| **PRIMARY**: SNR-matched M >= 3 gain over amplitude-ratio HAND (bar 0.05, CI excl. 0) | +0.016 [0.007, 0.024], **fail** | +0.042 [0.037, 0.048], **fail** |
| Override: UBM vs PERM (M >= 3) | UBM better by 0.028 [0.020, 0.036] | UBM better by 0.056 [0.051, 0.061] |
| Override: shuffled null, 200 reps | p = 0.005 | p = 0.005 |
| Networks passing | 0 of 2 | |
| **Verdict** | **CLOSED** | |

## What's worth keeping from the secondaries

- SC repeats and grows. Its unmatched M >= 3 gain over HAND_BASE is +0.113 (retest +0.094), and over HAND_FULL it's +0.064 (retest +0.039). When noise levels are matched, the gain over HAND_FULL drops to +0.042.
- NC repeats the retest almost exactly. Unmatched it's +0.036 over HAND_BASE and +0.025 over HAND_FULL. SNR-matched it's +0.017 and +0.016.
- Transfer got worse. NC-trained models now make SC M >= 3 predictions worse when UBM is added (-0.042; retest +0.026). SC -> NC looks large over HAND_BASE (+0.128), but that's mostly because HAND_BASE transfers badly. Over HAND_FULL it's +0.035.
- Within one magnitude scale the picture is mixed. NC ML gives +0.033 this time (the retest had -0.007, on fewer traces), NC Mw gives -0.024 and NC Md gives +0.103 on only 102 M >= 3 traces. No single scale shows a gain above 0.05 over HAND_FULL.
- The prediction I wrote down beforehand (CLOSED, NC about +0.010 and SC about +0.030 on the PRIMARY) was right on the verdict and close on NC. It underestimated SC.

## Is the thread real?

There's a real but small effect. In the retest and in this run (R3-12 had no amplitude-ratio feature set), on eight NC year files and three SC year files, UBM features add about 0.02 to 0.06 magnitude units at M >= 3 beyond what amplitude-ratio features already give, and 0.016 to 0.042 once noise level is matched. That falls below the size this project agreed would count, and the size depends on the network. By the rule fixed in advance the thread is closed, and I'm not proposing a fourth test.
