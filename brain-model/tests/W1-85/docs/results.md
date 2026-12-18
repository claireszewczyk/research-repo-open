# Results: idea #85, propofol REM-like hysteresis in UBM space

**Headline.** NULL, and the effect points the wrong way. On the way down, the frozen-UBM sleep probe's REM score is *not* higher than on the way back up. In 5 of 7 patients it is higher around the return of responsiveness (mean per-patient AUC_DU = 0.34, where 0.5 means no difference and > 0.5 is the predicted direction). The 200-rep shuffled-label null puts its 5th-95th percentile band at 0.31-0.69, so even the reversal is not distinguishable from what meaningless readouts produce. By the pre-registered rule the verdict is **NULL**.

The one pre-registered test that passed (H1b, REM score around LOC higher than pre-drug baseline) is not specific to UBM, and not specific to the way down. HAND does it more strongly. The REM score climbs at induction and **stays** high through maintenance and emergence, and the probe calls 54% of deep-maintenance windows "REM". There is no REM-like waypoint. To a human sleep probe, propofol anesthesia in general looks REM-ish.

All numbers below are in `results/main_results.json`, `results/s1_probe_validity.json`, `results/shuffled_label_null.json` and (exploratory) `results/exploratory_followups.json`. Figures are in `figures/`.

## Data actually used

- **Probe training: ds005207 Surrey PSG.** 20 nights, 37,310 windows (≤ 400 per class per subject).
- **Primary: ds004541.** 7 propofol patients (sub-02, 03, 04, 07, 08, 09, 10). sub-11 was excluded before data because its two sessions are a byte-identical duplicate with no LOC/ROC markers. Channel picks are per the pre-registered rule; see `results/build_meta/an_*_meta.json`. No target channel ended up "degraded". The EOG proxy was Fp1/Fpz/Fp2 for all 7.
- **Second: ds005620.** 20 subjects, comparing awake eyes-closed rest with propofol sedation rest. One 27-s file was skipped (D2).

## Probe validity gate (S1): passed

| Leave-subject-out on ds005207 | UBM | HAND | PERM |
|---|---|---|---|
| REM-vs-rest AUC (6 ch) | **0.879** | 0.880 | 0.823 |
| 5-class balanced accuracy | 0.652 | 0.644 | 0.583 |
| REM-vs-rest AUC (posterior 4 ch) | 0.876 | 0.883 | 0.822 |

Predicted: 0.88 / 0.86 / 0.78. The gate is ≥ 0.80, so UBM passes. UBM ties HAND on scalp sleep staging, the same tie round 1 died on.

## Pre-registered hypotheses

| Test | UBM | HAND | PERM | Pass rule (UBM) | Result |
|---|---|---|---|---|---|
| **H1** AUC_DU (±180 s around LOC vs around ROC) | **0.339** (2/7 > 0.5; sign-flip p = 0.88; Holm p = 1.0) | 0.425 | 0.172 | ≥ 0.60, Holm p < 0.05, > null 95th pct (0.693) | **fail** |
| H1b AUC_DB (around LOC vs pre-drug baseline) | 0.738 (6/7; p = 0.016; Holm p = 0.047) | 0.807 | 0.627 | ≥ 0.60, Holm p < 0.05 | pass |
| H2 AUC_SA (ds005620 sedation vs awake EC) | 0.406 (9/20; p = 0.89; Holm p = 1.0) | 0.619 (p = 0.047) | 0.469 | ≥ 0.55, Holm p < 0.05 | fail |

Predicted UBM values were H1 0.62, H2 0.60. Both were wrong.

## Shuffled-label null (200 reps each, labels permuted within ds005207 subjects)

| | observed mean AUC_DU | null 5th pct | null mean | null 95th pct | one-sided p |
|---|---|---|---|---|---|
| UBM | 0.339 | 0.306 | 0.484 | 0.693 | 0.89 |
| HAND | 0.425 | 0.453 | 0.580 | 0.707 | 0.97 |
| PERM | 0.172 | 0.404 | 0.502 | 0.602 | 1.00 |

The predicted UBM 95th percentile was ≈ 0.78. The real one is 0.69. As the skeptic expected, the null is wide. A probe trained on scrambled labels moves AUC_DU by ±0.2 on its own.

## Kill tests (UBM; HAND and PERM in the JSON)

| ID | What | UBM | Pass? |
|---|---|---|---|
| K1 | Frontal-pole EOG proxy regressed out | 0.313 | fail (the effect was never in the predicted direction) |
| K1b | Posterior-only probe (C3/C4/O1/O2) | 0.306 | fail |
| K1c | ds005620 after VEOG/HEOG regression | 0.389 (HAND 0.651, p = 0.016) | fail |
| K2 | SEF95-depth-matched down minus up (SD units) | +0.057, p = 0.46 | fail |
| K2b | ds005620 sed run 1 vs runs 2-3 (descriptive) | 0.508 (PERM 0.640, p = 0.006) | n/a |
| K3 | UBM − HAND / UBM − PERM on AUC_DU | −0.086 / +0.167 (p = 0.008) | fail (HAND is closer to the predicted direction than UBM) |
| K4 | Baseline read as W / maintenance read as N2+N3 (median fraction) | 0.78 / **0.33** | **fail** (maintenance is not read as NREM) |
| K5 | Drop-one-subject means all > 0.5; ≥ 5/7 positive | all 0.25-0.39; 2/7 | fail |
| K6a | Unconscious sides only (LOC→+180 vs ROC−180→ROC) | 0.360 | fail |
| K6b | High-gamma (EMG) windows removed | 0.339 | fail |
| K7 | Crops scaled separately | 0.316 | fail |

Predicted K1 0.56. Every UBM kill test sits on the same side as H1 (0.31-0.36). The reversed direction holds up after removing eyes, EMG, scaling differences or any one subject, and it is the opposite of the predicted effect.

## Exploratory (after seeing the results; not pre-registered; does not affect the verdict)

From `code/explore85.py`, writing `results/exploratory_followups.json`:

| | Maintenance windows called REM | ... called N2 | ... called W | AUC of U vs pre-drug baseline |
|---|---|---|---|---|
| UBM | 54% | 32% | 9% | 0.78 (6/7 > 0.5) |
| PERM | 66% | 16% | 16% | 0.84 |
| HAND | 31% | 14% | 29% | 0.82 |

The REM score rises at induction and stays elevated until after ROC (see `figures/rem_score_down_vs_up.png`). The simplest reading of the reversed H1 is that D is half pre-LOC (still partly awake), while U comes after a long drug exposure, and the probe reads drug-on EEG as REM-ish. That is the time-on-drug twin explaining the *direction*, not a hysteresis in brain state. The depth-matched comparison (K2) found no down/up difference at matched SEF95.

## Weird things, ranked by danger (things that could be silently wrong first)

1. **A human sleep probe's "REM" class is a catch-all for propofol EEG.** UBM calls 54% of deep maintenance REM, PERM 66%. Any "REM-like" claim from a sleep probe applied to anesthesia is uninterpretable without a K4-style check, because REM is the class you get when the input is neither awake-alpha nor slow-wave sleep. This failure is silent, because the probe still outputs confident numbers. K4 failed for all three feature sets.
2. **Scrambled weights produce the biggest, most "significant" effect.** PERM's AUC_DU = 0.17 lies far outside its own null (5th pct 0.40), and 6/7 patients agree. A study without a PERM control would have reported a strong (reversed) hysteresis from a network with random weights. Generic signal differences between induction and emergence windows (amplitude, slope, drug load) are enough to produce it.
3. **The second dataset's per-file scaling removes the drug's main signature.** ds005620 comes as separate 5-min files, so the UBM processor's RobustScaler normalizes awake and sedated files independently. That wipes out absolute power differences. It may be why UBM misses H2 while HAND (relative powers, SEF) catches it. This is a property of the processor, not a bug, but it makes UBM-vs-HAND comparisons on block-wise data unfair in HAND's favour.
4. **HAND, not UBM, finds "sedation looks more REM-like than awake" in ds005620, and it survives true VEOG/HEOG regression** (0.62 → 0.65, p = 0.016, 13/20). Interesting, but it is a HAND result. It wasn't a pre-registered HAND hypothesis, and it is mostly explained by item 1.
5. **Per-patient heterogeneity is huge.** AUC_DU ranges from 0.03 to 0.85 (sub-03 and sub-09 go the predicted way, the other five strongly the other way). LOC is defined by whichever stimulus failed first, and the procedures and co-medication aren't documented. n = 7 can't resolve this.
6. **ds004541 metadata is erratic.** channels.tsv marks many plainly good channels "bad" (and the reverse), so picks needed a QC rule (D1). sub-02's "F3" slot ended up at AF3. sub-11 is a duplicated, unmarked recording. None of this changes the null, but anyone reusing the set should re-check channels.

## Limits

- No drug concentration is logged in ds004541, so depth was matched with an EEG index (SEF95), not with drug level.
- ds005620 can't test hysteresis at all, and no public induction-and-emergence alternative exists on OpenNeuro.
- n = 7 limits the minimum exact p to 0.0078.
- Round 1's exact code wasn't available (D0). Controls were re-implemented from the written description.
