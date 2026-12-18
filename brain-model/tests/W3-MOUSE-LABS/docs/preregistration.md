# Pre-registration: W3 mouse sleep across labs, trained on mice

Written and hashed (SHA-256 in `docs/00_hashes.txt`) before any model was scored on real labels. The mouse windows were being built (label sampling only) while this was written. Code at hash time: `code/` (build_mouse.py, build_rat.py, merge_embed.py, analysis.py, w3lib.py).

## Question
Trained on mice, does frozen UBM-small add to an expert handcrafted rodent sleep-scoring set (HAND) for 3-state mouse sleep (wake, NREM, REM) when whole labs are held out?

## Data
- **Primary:** ds006366 MSSV, 92 mice, 5 labs, EEG1 + EMG at 128 Hz, 4-s expert epochs. Stage key 1=W, 2=NREM, 3=REM (round 2's label-only decoding). Code 4 is dropped.
- **Second dataset:** ds006269 Syngap1 rats, ses-01, all 24 rats, EEG1 (of 32), no EMG. It has no expert stages. Labels are round 2's accelerometer-immobility proxy, unchanged: 1 = sleep-likely (inside immobility bouts ≥ 60 s, skipping the first 20 s), 0 = quiet-wake-likely (bouts of 10-30 s). A rat is usable if the accelerometer is non-constant (≥ 1%) and it has ≥ 10 windows of each class. Up to 300 windows per class per rat, seed = rat number.

## Windows
- 8-s windows = pairs of 4-s epochs (2k, 2k+1) with the same valid label. Non-overlapping.
- **Transition-adjacent** = the epoch just before or after the pair has a different code (including 4).
- Up to **600 windows per mouse**, drawn uniformly at random from all eligible windows (natural class mix, seed = mouse number).
- **UBM input:** each EDF run is processed whole and separately with the official processor (`load_processor("small", device="eeg")`, notch kept). There is no concatenation.

## Declared electrode position (fixed before hashing)
- Mouse and rat EEG1 are declared at **Cz**. Reason: Cz is the midline point between the frontal and parietal screw sites used in rodent EEG. In round 3's within-site audit on these same mice, Cz was within 0.002 of the 8-position median on both NREM-vs-W (0.927 vs median 0.926) and REM-vs-NREM (0.964 vs 0.964). Cz is neither the best nor the worst position (the outlier was Pz).
- For the secondary 2-channel readout only, EMG is declared at **Iz** (posterior, nearest the neck muscle).
- **Sweep (kill test):** Fp1, Fz, Cz, Pz, Oz, C3, T7, O1. The signal is unchanged; only the declared position changes.

## Features
- **UBM:** UBM-small token mean (384-d) of the 1-channel EEG1 input. This is the primary readout. No "CHECK readout and model setup" verdict.md existed in Drive at hash time, so token-mean is primary.
- **Secondary readout:** per-channel token means concatenated (2 × 384), from the 2-channel EEG1 + EMG input.
- **PERM:** the same encoder with every parameter tensor's entries permuted within the tensor, seed 7, under identical preprocessing.
- **HAND** (expert rodent set, 2-s Welch):
  - EEG absolute and relative log power: delta 0.5-4, theta 5-9, sigma 9-15, beta 15-30, gamma 30-45 Hz.
  - log theta/delta, log total power (level), SEF95, SEF50, spectral entropy, theta peak frequency, log line length, log variance, skew, kurtosis.
  - EMG: log RMS, log 10-45 Hz power, log high/low ratio.
  - The raw 23 features plus their per-recording z-scored copies (label-free, over that recording's sampled windows) = 46 features.
- **HANDz:** the z-scored copies only (level-free). **HANDeeg:** the EEG features only (raw + z).
- **SPEC:** 45 one-hertz log-power bins (0.5-45 Hz) of EEG1, plus per-recording z copies.

## Model and evaluation
- Multinomial logistic regression (StandardScaler, no class weighting).
- C ∈ {0.01, 0.1, 1}, chosen per fold by inner GroupKFold(3) over training mice on a 15,000-window training subsample (seed 0), scored by Cohen's kappa.
- **Leave-one-lab-out** (5 folds). Every mouse is scored when its lab is held out.
- **Metric:** per-mouse Cohen's kappa (3-class), averaged over mice. Secondary: per-mouse macro-F1, per-class F1, accuracy on transition-adjacent vs stable windows, and kappa on true-W/NREM windows only.
- Tuned-GBM robustness: HistGradientBoosting (200 iterations) on HAND and on UBM+HAND.

## Hypotheses and tests

**Holm family** (α = 0.05, one-sided, paired bootstrap over animals, 2000 resamples):
- **P1 (primary):** per-mouse kappa(UBM+HAND) > kappa(HAND).
- **P2:** per-mouse kappa(UBM+HAND) > kappa(PERM+HAND).
- **P3 (second dataset):** in rats, mouse-trained probes give per-rat AUC (score = log P(NREM) − log P(W); sleep-likely vs quiet-wake-likely) with UBM+HANDz > HANDz. Level-free HAND is used because rat and mouse amplifier units differ, and there is no EMG in rats (EEG features only). **This is underpowered (6-12 rats) and directional only.**

**Reported alongside (not in Holm):** UBM vs HAND, UBM vs PERM, UBM+HANDz vs HANDz, UBM+HANDeeg vs HANDeeg, PERM+HANDeeg vs HANDeeg, UBM2ch+HAND vs HAND, GBM variants, and macro-F1 versions of P1 and P2.

## Kill tests and thresholds
- **K1 Position sweep.** Gain (UBM@pos+HAND − HAND) with bootstrap CI at all 8 positions. Count positions with CI lower bound > 0.
- **K2 Site.** (a) Per-lab mean gain: count of labs > 0. (b) Drop the lab with the largest gain and re-test. (c) 5-way lab decoding (balanced accuracy, GroupKFold(5) by mouse, 20k windows) from UBM, PERM, HAND and HANDeeg.
- **K3 PERM.** P2.
- **K4 REM-only or transitions-only.**
  - REM-only = REM-F1 gain CI > 0 while the W/NREM-only kappa gain CI includes 0 or lies below it.
  - Transitions-only = transition-window accuracy gain CI > 0 while the stable-window gain CI includes 0.
- **K5 Shuffled-label null.** 200 reps. Labels are permuted within each training mouse, and HAND and UBM+HAND are refit at the fold's chosen C on a fixed 15k training subsample (seed 7). Observed = same protocol with real labels. p = (1 + #null ≥ observed)/(1 + 200).
- **K6 Fine-spectrum twin.** SPEC+HAND vs UBM+HAND, and UBM+SPEC+HAND vs SPEC+HAND.

## Verdict rules (G = P1 mean per-mouse kappa gain)
- **BLOCKED:** fewer than 60 mice build, or the primary data fail.
- **NULL:** P1 Holm-adjusted p ≥ 0.05, or G < +0.005.
- **KILLED** (P1 passes but a twin explains it), if any of:
  - P2 diff ≤ 0 (PERM gains as much)
  - K1 CI > 0 at ≤ 3/8 positions
  - ≤ 3/5 labs positive **and** the drop-best-lab CI includes 0
  - K5 p ≥ 0.05
  - SPEC+HAND kappa ≥ UBM+HAND kappa
- **STRONG**, if all of:
  - P1 and P2 pass Holm
  - G ≥ +0.02
  - K1 CI > 0 at ≥ 7/8 positions
  - ≥ 4/5 labs positive, and drop-best-lab CI > 0
  - K5 p < 0.05
  - Not REM-only and not transitions-only
  - UBM+SPEC+HAND > SPEC+HAND with CI > 0
  - P3 diff > 0
- **WEAK:** any other outcome where P1 passes and nothing kills it. This includes G between +0.005 and +0.02, a result holding at only 4-6/8 positions, REM-only or transitions-only gains, P2 passing unadjusted but not after Holm, and P3 ≤ 0.

## Power
- The paired SD of per-mouse kappa differences is not known before the data are seen.
- Round 3's within-site per-mouse AUC differences (UBM − HAND, 92 mice, CI half-width about 0.012) imply SD ≈ 0.06. Kappa differences are assumed similar: SD 0.04-0.08.
- With n = 92 mice, SE = 0.004-0.008. A +0.02 gain at one-sided α = 0.0167 (worst Holm step, z = 2.13) has power **0.96 (SD 0.05), 0.80 (SD 0.065), 0.61 (SD 0.08)**. A +0.01 gain is only detectable if SD ≤ 0.04.
- **P3** (6-12 rats, AUC SD of differences about 0.05) detects only differences ≥ 0.05.

## Predicted numbers (made before seeing any result)

| Quantity | Prediction |
|---|---|
| HAND per-mouse kappa (LOLO) | 0.80 |
| UBM+HAND | 0.81 (G = +0.010, CI about ±0.008) |
| PERM+HAND | 0.803 |
| SPEC+HAND | 0.805 |
| UBM alone (EEG only) | 0.70 |
| PERM alone | 0.60 |
| GBM:HAND | 0.81 |
| UBM+HANDeeg − HANDeeg | +0.03 (bigger without EMG) |
| Sweep | gain > 0 at 7/8 positions, CI > 0 at about 4/8 |
| Lab decoding (bacc, chance 0.2) | HAND 0.75, UBM 0.55, PERM 0.45 |
| Where the gain sits | Mostly REM F1 (+0.03) and transition windows |
| Rats | HANDz 0.70 AUC, UBM+HANDz 0.70, diff 0.00 |
| Shuffled-null p | < 0.01 |
| **Predicted verdict** | **WEAK** (a small real gain, below +0.02, mostly REM) |

## Rules of conduct
Deviations are logged in `docs/deviations.md` before results are seen. No diagnosis or genotype claims. The UBM weights are CC BY-NC (non-commercial research only). CPU only.
