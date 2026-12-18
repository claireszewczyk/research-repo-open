# Round 3 results: the electrode position audit

**Headline: INTERMEDIATE by the pre-registered rule.** Round 1 should be re-run with a position sweep, at lower priority. When a probe is trained and tested at the same made-up position (round 1's design), the position barely moves the AUC. But UBM's lead over handcrafted features is about as small as that movement, so "beats handcrafted features" can flip with the position. Zero-shot transfer stays fragile even when humans and mice are declared at the same position.

- **Pre-registration.** `docs/10_preregistration_round3_position_audit.md`, SHA-256 `db6d76f1…`, committed in `88761e3` before any round 3 probe was fit.
- **Deviations.** `docs/06a_deviations.md` (R3-1, C chosen on a 12,000-window subsample to fit the night).
- **Raw numbers.** `results/round3_position_audit.json`.
- **Compute.** CPU only, $0 GPU, about 78 minutes for the audit itself.

## Why this round, and what it could and couldn't test

Round 2 found that the declared electrode position swung zero-shot results from 0.17 to 0.86. Round 1's ivy and volcano results also used made-up positions. Round 1's raw data is on Zenodo, which still refuses this environment, so round 1 itself couldn't be re-run. This round tests the design question instead. Does position matter when the probe is trained and tested at the same position, as in round 1? And does it matter for a non-brain signal? The mouse muscle (EMG) channel, fed in as if it were EEG, is the closest analogue to ivy available here.

## The numbers

Mean per-mouse AUC over 92 mice, probes trained on mice and tested on a held-out lab (5 folds). Handcrafted features don't use a position, so they have one number per row.

| Question | Task | UBM, lowest to highest across 8 positions | Range R | Handcrafted | Positions where "UBM vs handcrafted" flips | Call |
|---|---|---|---|---|---|---|
| Q1 within-site, mouse EEG | NREM vs wake | 0.897 (Pz) to 0.928 (Fp1) | 0.031 | 0.900 | 1 (Pz) | INTERMEDIATE |
| Q1 within-site, mouse EEG | REM vs NREM | 0.961 to 0.967 | 0.006 | 0.953 | 0 | ROBUST |
| **Q2 within-site, EMG as "EEG"** | **NREM vs wake** | 0.916 (Fz) to 0.942 (C3) | 0.026 | 0.924 | 1 (Fz) | **INTERMEDIATE (headline)** |
| Q2 within-site, EMG as "EEG" | REM vs NREM | 0.636 to 0.676 | 0.040 | 0.648 | 2 | FRAGILE |
| Q3 zero-shot, matched positions | NREM vs wake | 0.198 (Pz) to 0.703 (Oz) | 0.504 | 0.784 | 0 (handcrafted always wins) | FRAGILE |
| Q3 zero-shot, matched positions | REM vs NREM | 0.473 (Pz) to 0.864 (Fp1) | 0.391 | 0.501 | 1 | FRAGILE |

UBM's lead over handcrafted features at each position, with 95% bootstrap intervals over mice:
- **Q1 EEG, NREM vs wake:** +0.015 to +0.027 at 7 positions, all with intervals above zero. At Pz it's −0.004 (−0.018 to +0.009).
- **Q2 EMG, NREM vs wake:** +0.009 to +0.018 at 7 positions, and only 3 of them have intervals clear of zero (Oz, C3, T7). At Fz it's −0.008 (−0.029 to +0.008).

**Scrambled weights don't care about position.** They score 0.882–0.887 on Q1 NREM vs wake at every position. The position effect comes from what UBM learned, not from the architecture.

**Matched positions don't calm zero-shot calls.** The share of mouse windows called "wake" in Q3 still ranges from 52% (Cz) to 99% (Fz).

![Round 3 audit](../figures/fig5_round3_position_audit.png)

## What it means for round 1

| Round 1 claim | Margin in round 1 | Position swing within-site (this round) | Safe? |
|---|---|---|---|
| Ivy rain, UBM beats scrambled weights | +0.15 (+0.12 after dropping gap days) | up to 0.04 | Probably safe. The margin is 3–4 times the swing |
| Ivy rain, UBM beats handcrafted features | +0.029 (and +0.004 after dropping gap days) | up to 0.04 | **Not safe.** The margin is inside the swing |
| Ivy humidity, UBM beats handcrafted | +0.064 | up to 0.04 | Borderline |
| Volcano, UBM beats scrambled | +0.030 | up to 0.04 | **Not safe** |
| Volcano, UBM equals handcrafted | ≈0 | up to 0.04 | Unchanged, already a tie |

This extrapolates from mice to ivy and volcanoes, and the swing could be bigger or smaller on those signals. The audit says which round 1 claims are cheap to check. It doesn't settle them.

## Prediction scorecard

| | Predicted R | Actual R | Predicted call | Actual call |
|---|---|---|---|---|
| Q1 NREM vs wake | 0.03 | 0.031 | ROBUST | INTERMEDIATE (one flip at Pz) |
| Q1 REM vs NREM | 0.04 | 0.006 | ROBUST | ROBUST |
| Q2 NREM vs wake | 0.05 | 0.026 | ROBUST or INTERMEDIATE | INTERMEDIATE |
| Q2 REM vs NREM | 0.06 | 0.040 | ROBUST or INTERMEDIATE | FRAGILE (two flips) |
| Q3 NREM vs wake | 0.15 | 0.504 | FRAGILE | FRAGILE, far more than I guessed |
| Q3 REM vs NREM | 0.20 | 0.391 | FRAGILE | FRAGILE |

I got the size of the within-site swing about right. I didn't think about the fact that a small swing still matters when the lead it's measured against is small too.

## Side result, not a discovery

Trained on mice, UBM stages mouse sleep well (0.93 NREM vs wake, 0.96 REM vs NREM) and a little better than handcrafted features at most positions. The mouse's neck-muscle channel alone does about as well for NREM vs wake (0.94), because muscle tone drops in sleep. That's ordinary sleep science, and labs already score mice this way.
