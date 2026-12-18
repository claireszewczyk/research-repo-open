# Pre-registration, round 3: does the made-up electrode position decide brain-model results?

**Written 2026-12-16, after round 2's exploratory position sweep (`results/exploratory_position_sweep.json`) and before any analysis below.** SHA-256 is in `docs/10_preregistration_round3_position_audit.sha256`, committed before the code runs.

**Why.** In round 2, declaring the same mouse signal at a different scalp position moved zero-shot NREM-vs-wake AUC from 0.17 to 0.86. Round 1's ivy and volcano results also used made-up positions (C3/C4, Cz). Round 1's raw data sits on Zenodo, which refuses this environment today, so round 1 can't be re-run here. This round tests the design question that decides whether round 1 needs re-running: **does position also swing results when the probe is trained and tested at the same made-up position (round 1's design), including for a non-brain signal?**

**What I already know:**
- Round 2's mouse embeddings at the 8 positions below (EEG1 channel, UBM-small) are cached, and their zero-shot AUCs are known (that was the sweep).
- No within-site probe, no EMG embedding, and no matched-position human probe has been computed.

## Positions

Fp1, Fz, Cz, Pz, Oz, C3, T7, O1 (one channel, `standard_1020`). The same 8 as the round 2 sweep, so nothing is chosen after seeing results.

## Questions and tests

All AUCs are mean per-mouse AUCs on the round 2 windows (51,274 windows, 92 mice; same labels, same transition guard).

**Q1. Within-site, brain signal (round 1's design).** Mouse EEG1 at each position. Probe as in round 2 (StandardScaler + multinomial logistic regression, balanced, C by inner GroupKFold), trained **on mice**, evaluated **leave-one-lab-out** (5 folds). Tasks: NREM vs W (score log P(NREM) − log P(W)) and REM vs NREM. Comparisons: HAND (9 features, position-free, same leave-one-lab-out) and PERM0 at each position.

**Q2. Within-site, non-brain signal (closest analogue to ivy).** The mouse **EMG** channel fed as "EEG", built with exactly the same windows (same per-mouse seeds), through the same UBM processor. Same probe and leave-one-lab-out folds as Q1. Same tasks. HAND computed on the EMG windows.

**Q3. Zero-shot, matched position.** Human windows (ds006695, FP1-AFz channel) and mouse windows **both** declared at position X, for each of the 8 positions. The human probe is trained at X and applied zero-shot to mice at X. Same tasks as round 2 P1 and P4.

## Pre-registered decision rule, per question and task

Let R = max − min of UBM AUC across the 8 positions, and let S = the number of positions where UBM − HAND has the opposite sign to the majority.

- **ROBUST:** R ≤ 0.05 and S = 0
- **FRAGILE:** R > 0.10 or S ≥ 2
- **INTERMEDIATE:** anything else

The headline answer to "does round 1 need re-running?" comes from **Q2, NREM vs W** (non-brain signal, within-site):
- FRAGILE → yes, round 1's ivy and volcano results need a position sweep before they mean anything
- ROBUST → round 1's design is mostly protected (train and test share the position)
- INTERMEDIATE → re-run recommended, lower priority

No p-values are needed for R and S. They are descriptive ranges, reported in full. As a secondary check, the per-position UBM − HAND difference gets a bootstrap 95% CI over mice (2,000 resamples).

## My predictions

| | NREM vs W: R | REM vs NREM: R | Call |
|---|---|---|---|
| Q1 within-site EEG | 0.03 | 0.04 | ROBUST |
| Q2 within-site EMG | 0.05 | 0.06 | ROBUST or INTERMEDIATE |
| Q3 zero-shot, matched | 0.15 | 0.20 | FRAGILE |

**Reasoning:** a probe trained at the same position should absorb any fixed position offset. Zero-shot transfer has no such protection, even when positions match, because the human and mouse signals interact with the position embedding differently.

## Compute and rules

CPU only, $0 GPU. Same data, licences and ethics rules as round 2. Nothing is sent or posted.
