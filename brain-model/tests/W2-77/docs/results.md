# Results: W2 #77, a human motor probe on frozen UBM features, applied zero-shot to macaque ECoG

All numbers come from `results/results.json` (pre-registered analysis) and `results/posthoc.json` (post-hoc, labelled). AUC is movement vs rest. Macaque windows are scored by probes trained only on humans.

## Headline: NULL

UBM fails the human-side gate. It also fails every primary test, it never beats scrambled weights, and it loses to handcrafted features by a wide margin. The handcrafted features' own macaque "win" turns out to be mostly reward-eating muscle activity, not movement (danger item 1 below).

## Data actually used

- **Human:** 4,276 windows (2,476 movement) from 18 people at two centres:
  - OHSU sEEG, ds004473: 8 adults, keypresses
  - WSU ECoG, ds004770: 10 children, finger taps
- **Macaque:** 29 day×task units, 4,173 windows.
  - 693 windows (17%) were excluded for interpolated samples (pre-registered). One unit lost everything; one lost all movement windows.
  - Primary set: 2,424 windows (1,063 movement, 1,361 rest-run).
- **EXT01** (the only candidate "accelerometer") is flat in every file, so there is no motion sensor.

## Gate S1: does the probe work on held-out humans? FAIL

| Features | Leave-one-subject-out AUC (pooled) | Mean per-subject AUC |
|---|---|---|
| UBM | **0.589** | 0.620 |
| PERM0 / 1 / 2 | 0.530 / 0.516 / 0.540 | 0.533 / 0.523 / 0.548 |
| HAND (28 expert features) | 0.640 | 0.665 |
| HG only | 0.634 | 0.679 |
| BETA only | 0.517 | 0.545 |
| UBM + HAND | 0.630 | 0.662 |

- The pre-registered bar was UBM ≥ 0.70, so S1 fails, which by rule caps the verdict at NULL.
- OHSU sEEG subjects sit near chance for every feature set (UBM 0.45-0.62, HAND 0.45-0.55). Their nearest contacts were 8-53 mm from the hand knob.
- WSU subjects are higher (UBM 0.44-0.93, HAND 0.50-1.00). But WSU "rest" is a separate baseline recording, so some of that is recording-vs-recording, not movement.

## Primary family (macaque movement vs rest run, day-cluster bootstrap, Holm)

| Test | Result | p (raw → Holm) | Pass |
|---|---|---|---|
| T1 UBM > chance (200 shuffled-label refits) | AUC 0.587; null mean 0.470, null 95th percentile 0.764 | 0.308 → 1.0 | no |
| T2 UBM > best PERM (PERM0, 0.615) | −0.028 [−0.114, 0.063] | 0.73 → 1.0 | no |
| T3 UBM > HAND (0.813) | **−0.226** [−0.306, −0.147] | 1.0 → 1.0 | no |
| T4 UBM+HAND (0.764) > HAND | −0.049 [−0.080, −0.017] | 0.999 → 1.0 | no |

Primary AUC for every feature set:

| UBM | PERM0 | PERM1 | PERM2 | HAND | BETA | HG | UBM+HAND |
|---|---|---|---|---|---|---|---|
| 0.587 | 0.615 | 0.509 | 0.579 | 0.813 | **0.920** | 0.811 | 0.764 |

Adding UBM to HAND makes it worse, not better.

## Second-dataset test (train on one centre only)

| Trained on | UBM | PERM0 | HAND | UBM+HAND | BETA | HG |
|---|---|---|---|---|---|---|
| OHSU only | **0.410** | 0.583 | 0.478 | 0.439 | 0.920 | 0.811 |
| WSU only | 0.607 | 0.567 | 0.837 | 0.579 | 0.920 | 0.811 |

Not replicated. The OHSU-trained UBM probe reads the monkey backwards.

## Kill tests

| Kill test | UBM | best PERM | HAND | BETA | HG | Outcome |
|---|---|---|---|---|---|---|
| K1 within-run (movement vs inter-trial, same run) | 0.400 | 0.566 | 0.086 | 0.612 | 0.092 | UBM < 0.60: fails. See danger item 1 for why HAND and HG invert. |
| K2a EMG-band gate (668 movement / 1,162 rest) | 0.575 | 0.636 | 0.839 | 0.940 | 0.822 | UBM < 0.60: fails |
| K2b EMG-matched pairs (335) | 0.513 | 0.599 | 0.744 | 0.885 | 0.719 | UBM falls to chance |
| K3 per-day AUC, median [min, max] (27 units) | 0.639 [0.22, 0.92] | 0.572 [0.37, 0.79] | 0.886 [0.63, 1.00] | | | UBM > 0.5 on 67% of days; HAND on 100% |
| K3 Spearman(day number, UBM AUC) | −0.20 | | | | | no clear drift |
| K3 rest run recorded before the task run | 93% of days | | | | | run order is confounded with the label, so K1 decides |
| K4 simple features | 0.587 | | | 0.920 | 0.811 | **one beta number beats everything** |
| K5 20 random montage remaps | median 0.658, 95th percentile 0.722 (range 0.56-0.74) | | remaps 0.74-0.82 | | | The pre-registered map (0.587) is not cherry-picked; it's worse than most remaps. UBM > HAND in 0 of 20 remaps. |
| EMG-band power alone, primary | | | | | | 0.712 |

## K7 exploratory (not zero-shot, no claims)

- Leave-one-day-out reach vs press decoding from macaque movement windows: UBM 0.84, HAND 0.81, PERM0 0.66.
- Each day contains only one task, so this separates days or eras and reward type (food vs juice) as much as movement type. It is not evidence of a movement-type code.
- Mean human-probe score is about the same for reach and press windows.

## Post-hoc diagnostics (after results; not pre-registered)

| Contrast | UBM | PERM0 | HAND | BETA | HG | EMG alone |
|---|---|---|---|---|---|---|
| Inter-trial vs rest run, reaching | 0.665 | 0.548 | 0.977 | 0.812 | 0.971 | 0.974 |
| Inter-trial vs rest run, pressing | 0.682 | 0.536 | 0.962 | 0.856 | 0.964 | 0.961 |
| Within-run move vs inter-trial, reaching | 0.404 | 0.557 | 0.078 | 0.637 | 0.089 | 0.042 |
| Within-run move vs inter-trial, pressing | 0.396 | 0.577 | 0.095 | 0.576 | 0.093 | 0.097 |
| Primary, monkey B | 0.534 | 0.685 | 0.829 | 0.941 | 0.810 | 0.697 |
| Primary, monkey C | 0.646 | 0.537 | 0.795 | 0.899 | 0.813 | 0.786 |

- The shuffled-label null has SD 0.185, and 12% of random-label probes score above 0.70 on the macaque.

## Weird things, ranked by danger (things that could be silently wrong come first)

1. **HAND's 0.81 "movement" score in the macaque is mostly reward-consumption muscle activity, not movement.**
   - The 3-5 s after each movement onset (the inter-trial windows, when the monkey eats the food or takes its reward) has more high-gamma and 150-300 Hz power than the movement window itself (within-run HAND 0.08-0.10, EMG alone 0.04-0.10). It also has far more than the rest run (0.96-0.98).
   - The movement-vs-rest-run contrast is therefore mostly "task run full of chewing and licking vs quiet rest run".
   - Anyone reading this dataset with high-gamma alone would conclude "movement decoded at 0.8" and be wrong. EMG-band matching only partly fixes it (HAND 0.74).
   - Only relative beta behaves like a movement marker within the run (0.58-0.64). That is classic beta desynchronisation.
2. **Zero-shot AUCs from a high-dimensional probe are close to arbitrary here.** Probes trained on shuffled human labels give macaque AUCs with SD 0.185 (95th percentile 0.76). The day-level run difference is so large that random directions in UBM space separate it in either direction. Any single macaque AUC from a 384-d probe, including UBM's 0.587, means nothing without this null. HAND's own null wasn't computed (not pre-registered), so its 0.81 should also be read with care.
3. **The human training labels are weaker than they look.**
   - OHSU sEEG has no contact near hand cortex in several people, and every feature set is at chance there.
   - WSU rest is a separate baseline recording, so near-perfect WSU HAND AUCs (0.97-1.00 in 5 of 10 children) partly reflect recording identity.
   - The probe was trained on a weak, confounded human signal. That alone could produce this NULL even if UBM encodes movement well.
4. **The OHSU-only probe inverts on the monkey (UBM 0.41).** This is consistent with item 2: with no real signal, the direction is arbitrary.
5. **K7 reach-vs-press (UBM 0.84) looks like a win but is confounded** by day, era and reward type, because every day has only one task. Don't quote it.
6. **17% of macaque windows have wireless interpolation**, concentrated on certain days (monkeyc day05: 100%). The exclusion is pre-registered, but heavy dropout days are a different recording regime.

## Prediction check

| Quantity | Predicted | Observed |
|---|---|---|
| Human LOSO UBM / PERM / HAND | 0.75 / 0.68 / 0.83 | 0.59 / 0.53 / 0.64 (human side much weaker than expected) |
| Macaque primary UBM / PERM / HAND | 0.70 / 0.63 / 0.80 | 0.59 / 0.62 / 0.81 |
| BETA-only / HG-only | 0.68 / 0.74 | **0.92** / 0.81 |
| K1 UBM / HAND | 0.58 / 0.68 | 0.40 / 0.09 (HAND inverted by chewing) |
| Verdict | NULL or WEAK | **NULL** |
