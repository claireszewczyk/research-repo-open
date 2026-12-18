# W6 results: BCI calibration with few trials

Balanced accuracy (BA), within subject. k = labelled trials per class (MI) or target-containing inquiries (P300), 30 random draws per k, tested on later trials (early → late split). The primary score is BA averaged over k ∈ {2, 5, 10}.

- **Frozen UBM arm:** `base_chz`, chosen on odd ds004362 subjects only (`results/selection.json`). This is UBM-base with a 7-channel per-time-token readout, z-scored.
- **Contrast A:** that arm vs the best HAND at each k. The best HAND is an oracle pick on the confirmation subjects, which favours HAND.
- **Contrast B:** UBM + HAND features vs the same best HAND.

## Headline: nulls

| dataset | n | A gain [95% CI] | p (Holm) | B gain [95% CI] | p (Holm) | A − PERM (p) | sanity gate | pass |
|---|---|---|---|---|---|---|---|---|
| ds004362-even (EEGMMIDB MI) | 54 | −0.005 [−0.022, +0.014] | 0.69 (1) | −0.001 [−0.018, +0.016] | 0.56 (1) | +0.046 (0.004) | ok | no |
| ds007221 graz (MI, other lab) | 14 | +0.009 [−0.021, +0.035] | 0.27 (1) | +0.012 [−0.016, +0.038] | 0.19 (1) | +0.048 (0.0001) | **failed** (HAND 0.605 < 0.65 at k=20) → BLOCKED | no |
| ds006593 (P300, dry) | 21 | −0.031 [−0.040, −0.021] | 1.0 (1) | −0.026 [−0.035, −0.018] | 1.0 (1) | +0.005 (0.03) | **failed** (xDAWN 0.574 < 0.70 at k=20) → BLOCKED | no |

The pass rule is gain ≥ +0.03, Holm p < 0.05 and UBM > PERM, on ≥ 2 of 3 datasets. 0 of 3 datasets pass. The pre-registered prediction was A ≈ −0.03 / −0.08 / −0.13 and B ≈ −0.01 / −0.01 / −0.03, with an expected verdict of NULL. UBM did somewhat better than predicted on MI, but nowhere near the bar.

### Per-k gain (A / B)

| dataset | k=2 | k=5 | k=10 | k=20 |
|---|---|---|---|---|
| ds004362-even | −0.001 / +0.001 | −0.004 / −0.001 | −0.009 / −0.004 | – |
| ds007221 | +0.006 / +0.009 | +0.004 / +0.008 | +0.017 / +0.020 | +0.012 / +0.017 |
| ds006593 | −0.013 / −0.011 | −0.026 / −0.022 | −0.053 / −0.047 | −0.088 / −0.082 |

UBM does not help most at the smallest k, which was the core hope of label starvation. On ds004362, k = 2 is the closest to zero and it is still zero.

### Mean BA by k (selected arm, its PERM, best HAND)

| dataset | arm | k=2 | k=5 | k=10 | k=20 |
|---|---|---|---|---|---|
| ds004362-even | ts (best HAND) | 0.557 | 0.591 | 0.625 | – |
| | base_chz | 0.556 | 0.587 | 0.616 | – |
| | perm:base_chz | 0.526 | 0.543 | 0.552 | – |
| ds007221 | ts | 0.529 | 0.557 | 0.575 | 0.605 |
| | base_chz | 0.535 | 0.561 | 0.592 | 0.617 |
| | perm:base_chz | 0.506 | 0.516 | 0.522 | 0.540 |
| ds006593 | xdtsz | 0.517 | 0.531 | 0.558 | 0.596 |
| | base_chz | 0.503 | 0.505 | 0.504 | 0.508 |
| | perm:base_chz | 0.499 | 0.499 | 0.501 | 0.503 |

Every arm × k is in `results/tables/*_main_bacc_by_arm_k.csv`.

- **Token-mean (tm) readouts.** On MI they score 0.50–0.53 at every k: whole-window averaging throws away the motor-imagery signal.
- **HANDz.** HANDz equals HAND exactly for the MI pipelines, because they are affine-invariant. On ERP, z-scoring helps xDAWN (xdtsz > xdts).

## Shuffled-label null (200 reps, primary k)
- Every real arm on ds004362 and ds007221 sits above its null 95th percentile (p = 0.005, the floor for 200 reps).
- On ds006593 the selected UBM arm is **inside** its null: observed 0.504, null 95th percentile 0.508. UBM has no detectable P300 information at these k.
- **Null of the gain** (UBM minus oracle best HAND, both refitted under shuffled labels):

  | dataset | observed gain | null 95th percentile | p |
  |---|---|---|---|
  | ds004362 | −0.005 | 0.008 | 0.29 |
  | ds007221 | +0.009 | 0.004 | 0.025 |
  | ds006593 | −0.031 | 0.004 | 1.0 |

  On Graz the small gain beats the null, but it is far below +0.03, and the kill and drift tests below remove it.

## Kill tests
- **PERM:** UBM beats its weight-permuted twin on both MI sets by about +0.05 (p ≤ 0.004). The pretrained weights carry real MI information. On P300, UBM − PERM = +0.005, about nothing.
- **Eye/EMG (frontal and temporal channels removed, 16-channel MI montage, 8-channel ERP montage):**

  | dataset | gain, full montage | gain, kill montage |
  |---|---|---|
  | ds004362 | −0.005 | −0.018 |
  | ds007221 | +0.009 | +0.001 |
  | ds006593 | −0.031 | −0.038 |

  Removing frontal and temporal channels makes UBM look worse relative to HAND everywhere. Part of whatever UBM edge there was sits in channels that carry eye and muscle activity.
- **EOG/EMG boring twin (Graz HEO/VEO/EMG log-variance):** BA is 0.51–0.52 at every k. Artefact channels alone barely decode L/R. The correlation between twin BA and the per-subject UBM gain is r = 0.03.
- **A few subjects:** the drop-top-3 gain is −0.014 (ds004362), −0.009 (ds007221) and −0.037 (ds006593). The Graz +0.009 is carried by 3 subjects.
- **Run/session drift:** at k = 10 with a random interleaved split, the Graz gain flips from +0.016 (early → late) to −0.025. On ds004362 it goes from −0.009 to −0.023. The small Graz edge exists only in the early → late direction. It does not survive the drift check.
- **Performers** (best HAND at k=10 ≥ 0.60):

  | dataset | n | gain |
  |---|---|---|
  | ds004362 | 26 | −0.028 |
  | ds007221 | 4 | −0.018 |
  | ds006593 | 3 | −0.059 |

  Among subjects where BCI works at all, UBM is worse than HAND.

## Warm start (secondary, pre-registered, D3: PCA to 256 dims, 5 draws)

Training data is every other subject's trials plus k of the new subject's; testing is on the new subject's late trials. This is held out by subject.

| dataset | hand block | UBM (base_chz) | UBM+HAND | PERM | gain UBM vs hand (p) | gain UBM+HAND vs hand (p) |
|---|---|---|---|---|---|---|
| ds004362-even | 0.70 | 0.73 | 0.74 | 0.64 | +0.032 (0.066) | +0.034 (0.044) |
| ds007221 | 0.68 | 0.71 | 0.72 | 0.56 | +0.030 (0.075) | +0.038 (0.030) |
| ds006593 | 0.62 | 0.52 | 0.53 | 0.51 | −0.107 (1.0) | −0.091 (1.0) |

Values are BA averaged over k ∈ {2, 5, 10}. k barely matters in warm start: at k = 0 the scores are already within 0.01 of k = 10.

This is the only place UBM looks better than hand features, by about +0.03 on both MI datasets. It is not the primary test, it is not Holm-corrected, and the hand block here is weak: a single 8–30 Hz re-centred tangent vector, no filter bank. Ranked as weird finding #2 below.

## Weird findings, ranked by danger
1. **P300 data is weak, so this BLOCKED result may be mine and not the dataset's.**
   - The hand pipelines reach only 0.57–0.60 at k = 20. The grand-average target − non-target difference at Pz shows a positive bump at 280–380 ms, but it is only ~3 µV, against a single-trial SD of ~9 µV.
   - Per-subject peak latencies scatter from 90 to 730 ms.
   - That pattern fits trigger-timing jitter in my event alignment as well as it fits dry-electrode noise. I did not resolve which.
   - Before anyone reuses the P300 numbers, check the event offsets against the dataset's own documentation. The waveforms are in `results/diagnostics/`.
2. **The warm-start "win" for UBM on MI (+0.03, both datasets) uses a weak HAND baseline.** PERM also reaches 0.64 cross-subject on ds004362, so random features of the raw signal already transfer. A fair test needs a filter-bank, aligned HAND warm start. This is the one thread worth following (see the call below).
3. **Graz fails its own sanity gate.** HAND is 0.605 at k = 20, against a gate of 0.65. Either the 8 s window or 25-channel montage suits this lab badly, or these subjects are weak imagers. Its numbers are shown but not interpreted.
4. **D5 fragment fix.** The 0.45 s gap rule split some P300 inquiries into fragments that were a lone target flash. The fix re-attaches neighbouring fragments. ERP only; logged before looking.
5. **The oracle best-HAND bias is visible in the null.** The gain null is centred below zero (best of 8 HAND arms under shuffled labels). This makes the gain-null p less conservative than the sign-flip p; both are reported.

## Deviations
D1–D6 are in `docs/deviations.md`:
- D1: .tmp glob fix.
- D2: separate combo pass.
- D3: warm-start PCA and 5 draws.
- D4: container restart.
- D5: ERP fragment draw fix.
- D6: extras summariser added after the hash.

None of them touches the primary contrast definitions.

## Call on another round
**No more rounds on frozen-UBM within-subject calibration.** It ties HAND on MI, loses on P300, and does not help most at the smallest k. The only live thread is cross-subject warm start on MI. Spend at most one small round on it, and only against a strong aligned filter-bank HAND warm start, before it counts as a hit.
