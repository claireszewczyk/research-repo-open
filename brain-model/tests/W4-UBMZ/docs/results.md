# W4 UBMz sleep confirmation: results

All numbers come from `results/` (`summary.json`, `all_contrasts.json`, `scores.csv`, `per_night_kappa.csv`, `null_reps.csv`, `tables.md`). The pre-registration is `docs/preregistration.md` (SHA-256 in `docs/00_hashes.txt`; uploaded to Drive at 06:43 UTC, before any analysis). Deviations D0–D2 were logged before the results; D3–D5 after, and none of them changes a test or a threshold.

## Headline

**NULL.** Per-night z-scoring of UBM-base embeddings did not reliably add to level-free handcrafted features on new data.

- In **ds007181** (59 nights), UBMz-base+HANDz vs HANDz was **−0.007 kappa** (95% CI −0.022 to +0.007; Holm p = 0.85). The median night gained exactly 0, and 47% of nights improved.
- In **Surrey ds005207** (19 nights), it was **+0.035** (CI +0.014 to +0.060; Holm p = 0.001). But the pre-registered shuffled-label null put that at **p = 0.060**, just short of the 0.05 bar.

The primary needed both datasets, so it fails in either case. The W4 post-hoc lead (+0.049 on ds005555) does not replicate as a general effect. At best it is lab-dependent: absent in one lab, plausible but not confirmed in the other.

The leak kill (K3, first-hour z-score) did **not** fire. Where a gain existed (Surrey) it survived first-hour statistics, and even grew relative to an equally first-hour-normalised HANDz. But first-hour statistics make every arm much worse in absolute terms (HANDz −0.10 to −0.14 kappa). And adding EOG/EMG features absorbs the gain (K4 fires in both labs).

## Data actually used

| | ds007181 | ds005207 (Surrey) |
|---|---|---|
| nights built / analysed | 59 / 59 | 19 / 19 |
| scored windows (≤40 per stage per night) | 11,196 | 3,800 |
| failures | none | none after alias/date fixes D1, D2 |

## Primary (Holm over 2; z-statistics from the scored windows, exactly as W4; N = all; 5-fold night-held-out CV)

| dataset | κ HANDz | κ UBMz-b+HANDz | Δ [95% CI] | p | Holm p | shuffled null p | pass |
|---|---|---|---|---|---|---|---|
| ds007181 | 0.642 | 0.634 | **−0.007 [−0.022, +0.007]** | 0.85 | 0.85 | 0.69 | no |
| ds005207 | 0.649 | 0.684 | **+0.035 [+0.014, +0.060]** | 0.0005 | 0.001 | **0.060** | Holm yes, null no |

Shuffled-label null (200 reps per dataset, labels permuted within each training night): null mean +0.002 / −0.002, null SD 0.016 / 0.023, 95th percentile +0.027 / +0.037. With 19 nights, two near-chance probes differ by ±0.02 kappa by luck alone. That is why the Surrey null is wider than the bootstrap CI suggests.

My predictions were +0.025 in both; I got −0.007 and +0.035. The predicted verdict was KILLED 40%, NULL 30%, WEAK 22%, STRONG 8%. It came out NULL, but not mainly through Surrey's power as I expected: the larger dataset simply showed nothing.

## Secondary family (Holm over 6)

| test | ds007181 Δ [CI] (Holm p) | ds005207 Δ [CI] (Holm p) |
|---|---|---|
| S1 does z-scoring help? UBMz-b+HANDz vs UBM-b+HANDz | +0.004 [−0.012, +0.020] (0.31) | **+0.029 [+0.005, +0.054] (0.03)** |
| S2 is it the learned weights? vs PERMz-b+HANDz | **+0.039 [+0.021, +0.054] (0.003)** | **+0.094 [+0.069, +0.122] (0.003)** |
| S4 few labels (N = 4) vs HANDz | +0.008 [−0.001, +0.016] (0.07) | **+0.036 [+0.016, +0.060] (0.003)** |

- **Z-scoring does help UBM itself, in both labs.** UBMz-b alone beats UBM-b alone: +0.016 [+0.000, +0.030] and +0.039 [+0.013, +0.069] at N = all, and +0.063 and more at N = 4. UBM-small behaves the same way (+0.027, +0.053).
- **But in ds007181, neither raw nor z-scored UBM adds anything on top of HANDz.** UBM-b+HANDz − HANDz = −0.011; UBMz-b+HANDz − HANDz = −0.007. The home-turf "UBM beats HAND on sleep" (+0.04 on BOAS) does not reproduce in this lab either.
- **Scrambled weights never help.** PERMz-b+HANDz is below HANDz in both labs (−0.046, −0.059), so whatever UBMz carries is from the learned weights, not width or normalisation.

## Per-stage F1 (UBMz-b+HANDz vs HANDz, N = all)

| stage | ds007181 | ds005207 |
|---|---|---|
| W | −0.006 [−0.030, +0.015] | +0.021 [−0.019, +0.066] |
| **N1** | +0.009 [−0.012, +0.029] | +0.031 [−0.012, +0.085] |
| N2 | −0.018 [−0.038, +0.001] | +0.002 [−0.021, +0.025] |
| N3 | −0.011 [−0.026, +0.002] | **+0.038 [+0.018, +0.061]** |
| **REM** | +0.011 [−0.007, +0.029] | **+0.043 [+0.007, +0.081]** |

N1 does not move significantly anywhere. REM and N3 carry the Surrey gain. REM is the stage where eye movements dominate, which fits K4.

## Kill tests

| kill | ds007181 | ds005207 | fires? |
|---|---|---|---|
| K1 PERMz matches UBMz | PERMz-b+HANDz − HANDz = −0.046; S2 p = 0.0005 | −0.059; S2 p = 0.0005 | no |
| K2 one or two nights | after dropping sub-46, sub-12: −0.011 [−0.025, +0.002] (moot: no gain to begin with) | after dropping sub-026, sub-004: **+0.023 [+0.007, +0.042]**; 68% of nights positive | yes (ds007181 only, trivially) |
| **K3 first-hour leak** | UBMz-b+HANDz[hour] − HANDz[hour] = +0.029 [+0.012, +0.046] | **+0.097 [+0.054, +0.146]** | **no** |
| K4 EOG/EMG absorbs it | UBMz-b+HANDz+EXGz − HANDz+EXGz = **−0.037 [−0.049, −0.025]** | +0.019 [−0.002, +0.041] | **yes, both** |

Since the primary failed, the kills do not decide the verdict. They do say what the effect is and isn't:

- **Not a stage-mix leak in the sense feared.** With statistics from the first hour (which knows nothing about the rest of the night), UBMz still adds to HANDz in both labs. With label-free whole-night statistics, Surrey keeps +0.033 [+0.009, +0.057] and ds007181 stays at −0.007.
- **But the first hour is a poor normaliser for everything.** HANDz[hour] loses 0.10 (ds007181) and 0.14 (Surrey) kappa against HANDz[eval]. UBMz[hour]+HANDz[hour] is still 0.04–0.07 below plain HANDz[eval]. UBMz looks good under first-hour statistics mainly because it is hurt less than HANDz.
- **There is a small label-selection leak in the W4 recipe itself.** z-statistics from the ≤40-per-stage scored sample (chosen using labels) beat label-free whole-night statistics for HANDz by +0.013 (ds007181) and +0.022 (Surrey). It inflates every z-scored arm about equally, so it does not explain the UBMz contrast. But absolute HANDz/UBMz levels in W4 and here are a little optimistic.
- **EOG/EMG.** HANDz+EXGz beats HANDz by +0.045 in ds007181. Once eye and chin features are in, UBMz makes things worse there (−0.037) and adds a non-significant +0.019 in Surrey. Whatever UBMz contributes overlaps heavily with what a PSG's own EOG/EMG channels give for free.

## Few labels (N = 4, 20 draws per fold)

ds007181: HANDz 0.547, UBMz-b+HANDz 0.555 (+0.008, n.s.). Surrey: 0.603 vs 0.639 (+0.036, significant). Same pattern as N = all: nothing in one lab, a gain in the other.

## Bonus: across labs (descriptive)

| arm (eval z) | Surrey → ds007181 | ds007181 → Surrey |
|---|---|---|
| HANDz | **0.589** | **0.606** |
| UBM-b+HANDz | 0.435 | 0.482 |
| UBMz-b+HANDz | 0.542 | 0.570 |
| UBMz-b alone | 0.538 | 0.571 |
| PERMz-b+HANDz | 0.528 | 0.573 |
| HANDz [hour] | 0.335 | 0.360 |
| UBMz-b+HANDz [hour] | 0.350 | 0.393 |

Z-scoring repairs most of the damage that raw UBM does across labs (+0.11 and +0.09 over UBM-b+HANDz), which fits the "fingerprint" story. But UBMz still loses to HANDz alone, and first-hour statistics wreck transfer for every arm.

**Lab identification** (AUC, night-grouped CV): raw HAND 0.992, raw UBM-b 0.991, PERM-b 0.859, UBMz-b with first-hour statistics 0.901. Every eval-z-scored block is exactly 0.500, but that is by construction (each night is centred and scaled on its own scored windows, so a linear probe has nothing to grab; D4). It is not proof that the fingerprint is gone. With first-hour statistics, most of the lab fingerprint comes back.

## Caveats

- Two labs only; one (Surrey) is small. A real +0.02 had ~40% power there. ds007181 had ~85% power for +0.02 and showed −0.007, so a +0.02 general effect is unlikely, though not excluded (the CI upper bound is +0.007).
- ds007181 includes 27 zoster-associated neuralgia patients. Group was never used or tested.
- All analyses use W4's sampling of ≤40 epochs per stage per night, so kappa is computed on stage-balanced test sets, not natural nights. That matches W4 and is not the clinical setting.
- Surrey EEG is 128 Hz native; ds007181 was downsampled from 1024 to 256 Hz for memory before UBM's own resampling to its rate. Both are within-lab constants.
- Research use only. No diagnosis claims.
