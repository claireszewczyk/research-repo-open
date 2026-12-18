# Preregistration: W5 sleep onset follow-up

Written 2026-12-17 (about 11:46 UTC). It is a small, pre-registered follow-up to **W4 sleep onset base** (verdict WEAK). Its SHA-256 is in `docs/00_hashes.txt`. Every later change goes in `docs/deviations.md`, dated, and says whether it was made before or after any result was seen.

What had happened before this was written: one Surrey plumbing night (sub-001) was built to test the loader. I looked only at shapes, the stage counts, the first epoch onset (11 s) and the timing. The full feature build (HAND + UBM tokens, no labels used except to choose which epochs to cache, exactly as W4) was started at 11:45 UTC, before this file was hashed, so that the long CPU build overlaps with writing. No model has been fitted and no label-vs-feature number has been computed (logged as D1).

## Question
W4 found that frozen UBM-base adds to level-free expert sleep features (HANDz) for telling **wake (W) from N1** within a night, clearly in HMC (+0.039 within-night AUC) but only marginally in ds007181 (+0.010, missed the shuffled-label null, p 0.09; the regularisation C sat at the lower edge of its grid in every fold). Two open questions:
1. Is the ds007181 shortfall an artefact of the C grid? (Rerun with a much wider grid fixed here.)
2. Which is typical, HMC's +0.04 or ds007181's +0.01? (A third independent lab: Surrey ds005207.)
3. Does UBM still add once HAND gets a tuned nonlinear learner (gradient boosting)? W4's exploratory boosted HAND closed most of the ds007181 gap.

Within one lab at a time, people held out. **No cross-lab claims.** Not covered here (other sessions): cross-lab staging (W3), single-channel sleep without EOG/EMG (W5 single-channel), multi-lab 5-stage kappa (W5 meta-analysis). This test is only wake vs N1 and onset timing.

## Data (public, consented, de-identified)
- **Surrey, OpenNeuro ds005207** (CC0; read from `s3.amazonaws.com/openneuro.org`). PSG files in `sourcedata/sub-XXX/ses-001/VALnn_psg.edf` with the technician AASM scoring in `VALnn_Sleep profile_psg.txt` (30-s epochs; labels Wake, N1, N2, N3, N4→N3, REM; "A"/Artefact dropped). 19 PSG nights from 19 different people (the 20th profile has no PSG EDF). EEG F3, F4, C3, C4, O1, O2 referenced to the contralateral mastoid, **128 Hz native**; EOG1:A2 and EOG2:A1 (128 Hz); chin EMG1:EMG3 (256 Hz). Profile times are matched to the EDF start time (first kept epoch onset about 11 s, as W4 UBMz found). Known traps handled exactly as in W4 UBMz: sub-019/026 name the same montage `F3:M2…`, `E1:M2`, `E2:M1`; sub-004's profile has times without dates (date taken from the `Start Time` header, a day added at midnight rollover). Nights are analysed if they have >= 10 W and >= 10 N1 epochs (HMC's rule in W4).
- **ds007181** (CC0, S3): the same 59 nights as W4, same loader, same channels (HAND: Fp1 Fp2 F3 F4 C3 C4 O1 O2 Cz; UBM: Fp1 Fp2 F3 F4 C3 C4 O1 O2; no-eye: F3 F4 C3 C4 O1 O2).
- **HMC** (CC BY 4.0, approved Hugging Face mirror `dronefreak/HMC-Sleep-Staging`, data shards only): the same 52 nights (35 Hz low-pass group) as W4. **Reported replication only**: same tests, but it is not part of either test family and not in the verdict rule.
- Each night is a different person in all three sets, so night = subject.

## What is reused unchanged from W4
Epoch selection (all W and N1 epochs of the night, every epoch within −10..+10 of a sleep-onset transition = an N1 epoch preceded by >= 4 W, plus a seeded random 20 each of N2, N3, REM for the 5-stage secondary, with inverse sampling weights); HAND (home-turf per-channel block + coherence + the sleep block: alpha attenuation, theta, vertex-wave proxies, EOG slow/rapid eye movement proxies, EMG power/relaxation, spectral edge); HANDz (HAND z-scored per night over all scored epochs, label-free); the rich peripheral (K3) and rich alpha (K4) blocks; UBM via the official processor on each whole night, one 30-s window per epoch, token mean; UBM-small, UBM-base, PERM-base (every weight tensor permuted, seed 7); no-eye UBM-base; outer 5-fold night-grouped CV (fixed permutation, seed 0); training on W and N1 of training nights; metric = **within-night AUC** (W vs N1) on out-of-fold scores, averaged over nights; the S1 onset-latency and S2 N1-F1 code; the K1-K6 kill-test code and thresholds.

Surrey channel choices (new, fixed here): HAND EEG = F3 F4 C3 C4 O1 O2 (no Cz, no Fp); occipital = O1 O2; central = C3 C4; EOG = EOG1:A2, EOG2:A1; EMG = EMG1:EMG3. UBM input = F3 F4 C3 C4 O1 O2. **No-eye (K2) for Surrey = C3 C4 O1 O2** (F3/F4 removed, the channels nearest the eyes).

## What changes (from the brief)
1. **C grid** for every logistic model (wake-vs-N1 arms and the 5-stage model): **C ∈ 10^-4 … 10^3, 15 log-spaced values** (`numpy.logspace(-4, 3, 15)`), chosen by inner 3-fold night-grouped CV on training nights (pooled AUC; macro one-vs-rest AUC for 5-stage), as in W4. If the chosen C still sits on a grid edge in >= 3 of 5 folds, that is reported; the grid is **not** extended again.
2. **Tuned gradient-boosted HAND (GBM-HAND)**, the co-primary baseline: `HistGradientBoostingClassifier` on **HAND + HANDz** (raw and per-night z-scored features side by side), class_weight balanced, max_iter 500, early stopping on a 10% validation split (n_iter_no_change 20), random_state 0. Hyperparameters chosen by inner 3-fold night-grouped CV on training nights (pooled AUC) over a fixed grid of 4: **learning_rate ∈ {0.05, 0.1} × max_leaf_nodes ∈ {15, 31}**, l2_regularization 1.0, min_samples_leaf 20.
3. **GBM-HAND+UBM**: the same tuned GBM (same grid, same inner CV) on HAND + HANDz + the first **32 principal components of UBM-base token means** (PCA fitted on the training nights' W/N1 epochs inside each outer fold, after standardising; test nights projected). PCA keeps the learner identical and the added block small, so the only difference between the two GBMs is UBM information.
4. Attention-pooling arms, the lab-ID test and the HMC-channel-set embedding are **not** run (descriptive in W4; within-lab only here).

## Hypotheses and tests
Primary datasets: **Surrey** and **ds007181**. Each family is Holm-corrected over these two datasets (m = 2).

**Family A (primary): UBM adds to logistic HANDz.** gain_A = AUC(UBM-base token mean + HANDz, logistic) − AUC(HANDz, logistic).
**Family B (co-primary): UBM adds to GBM-HAND.** gain_B = AUC(GBM on HAND+HANDz+UBM-PC32) − AUC(GBM on HAND+HANDz).

For each family and dataset:
- one-sided paired sign-flip test over nights (10,000 flips) on per-night AUC differences, Holm over the 2 datasets;
- 95% CI by night bootstrap (5,000);
- **shuffled-label null, 200 reps**: W/N1 labels permuted within each night (per-night counts kept); both models refitted with the hyperparameters chosen in each outer fold of the real run (and, for B, the PCA refitted per fold as in the real run); p = (1 + #null >= observed) / 201.
- **A dataset passes a family** if Holm p < 0.05 **and** the CI lower bound > 0 **and** the null p < 0.05 **and** the mean gain >= +0.010 (W4's minimum).
- **A family passes** only if it passes in **both** Surrey and ds007181.

Pre-registered descriptive (no test, no verdict role): **best-vs-best** = AUC(logistic base+HANDz) − AUC(GBM-HAND), with CI and sign-flip p, so the verdict can say plainly whether the UBM model beats the strongest HAND model. If UBM beats logistic HANDz but not GBM-HAND, the verdict says so.

**Secondaries** (Holm over 6 tests = 3 × 2 primary datasets; HMC reported the same way, outside the Holm family):
- **S1 onset timing** (W4 code): out-of-fold P(N1) from logistic HANDz and base+HANDz over −10..+10 epochs around each transition; per-model threshold at a **matched 10% false-alarm rate** on stable wake (W epochs outside any transition window, pooled over nights); latency = first epoch k with score above threshold at k and k+1 (11 if never); per-night mean difference (HANDz − base+HANDz, positive = base earlier); one-sided Wilcoxon over nights with >= 1 transition.
- **S2 N1 F1 in 5-stage staging** (W4 code): multinomial logistic, HANDz vs base+HANDz, inverse-sampling-weighted per-night N1 F1, one-sided sign-flip.
- **S3 UBM-small vs base**: AUC(base+HANDz) − AUC(small+HANDz), one-sided sign-flip (base > small).

## Kill tests (the W4 set, unchanged; applied to Family A in each dataset where it passes; any one firing → KILLED)
- **K1 PERM**: PERM-base+HANDz gain >= half of base's gain, or base+HANDz − PERM+HANDz < +0.005, or that paired sign-flip p >= 0.05.
- **K2 eye channels**: gain with eye-adjacent channels removed from UBM's input (ds007181 Fp1/Fp2; Surrey F3/F4; HMC F4) < half of the full gain.
- **K3 rich EOG/EMG twin**: in both primary datasets, base adds nothing on top of HANDz + rich peripheral block (CI includes 0).
- **K4 rich alpha twin**: in both primary datasets, base adds nothing on top of HANDz + rich alpha block (CI includes 0).
- **K5 time of night**: time-matched W/N1 pairs gain CI includes 0 while the unmatched CI does not, or time-only AUC >= 0.75 and the gain's CI includes 0 once time features are in both models.
- **K6 top-5 nights**: dropping the 5 nights with the largest gains leaves a mean gain <= 0.
(As in W4, K3/K4 fire only if both primary datasets show it; the others fire if either does. For K3/K4 where only one primary dataset passes A, the rule is applied to that dataset alone.)

## Verdict rules
- **STRONG**: Family A passes (both datasets), no kill test fires, Family B passes (both datasets), and >= 1 secondary passes after Holm.
- **WEAK**: Family A passes in both datasets with no kill firing, but Family B fails or no secondary passes; or Family A passes in exactly one dataset with no kill firing there.
- **NULL**: Family A fails in both datasets.
- **KILLED**: Family A passes in >= 1 dataset but a kill test fires there.
- **BLOCKED**: data could not be obtained or labels were unusable.
Whatever the call, the verdict states the Family B result plainly, and HMC is reported as a replication.

## Power
With 19 Surrey nights, one-sided alpha 0.05 (before Holm), a true gain of +0.02 has power about 0.85 if the per-night SD is 0.03 and about 0.55 if it is 0.05; +0.01 has about 0.35-0.55. The shuffled-label null is the harder bar with few nights (W4 UBMz saw the Surrey null 95th percentile at +0.037 kappa). ds007181 has 59 nights (power for +0.01 at SD 0.024 ≈ 0.9 for the sign-flip; the null was the binding constraint in W4).

## Predicted numbers (my guesses before any result)
| quantity | Surrey | ds007181 (wide C) | HMC (wide C) |
|---|---|---|---|
| within-night AUC, HANDz | 0.90 | 0.908 | 0.902 |
| UBM-base + HANDz | 0.915 | 0.918 | 0.940 |
| gain_A | +0.015 | +0.010 | +0.038 |
| gain_A null p | 0.10 | 0.09 | 0.005 |
| GBM-HAND | 0.905 | 0.915 | 0.920 |
| gain_B | +0.008 | +0.004 | +0.020 |
| best-vs-best (linear UBM − GBM-HAND) | +0.010 | +0.003 | +0.020 |
| chosen C (ds007181) | | at or near 1e-4 to 1e-3 | |
| S1 shift (epochs) | +1.0 | +1.4 | +1.9 |
| S2 N1 F1 change | +0.02 | +0.03 | +0.05 |
| S3 base − small | +0.002 | +0.001 | +0.002 |

Probabilities: Family A passes in both 15%, in exactly one 30%, in neither 55%. Family B passes in both 5%. Most likely verdict: **NULL** (55%), then WEAK (30%), KILLED (10%), STRONG (5%). I expect the wider grid to change ds007181 very little (W4's both arms were already strongly regularised).

## Compute plan
CPU only (4 cores, 16 GB). One fresh process per night writes `cache/<ds>/<night>.npz` atomically; reruns skip finished nights; raw files are deleted after caching. Arms write `results/arms/<ds>_<arm>.npz` and null reps `results/null/<ds>_<family>_<rep>.json` atomically and are skipped when present, so the run resumes after a restart.

## Rules
Non-commercial research (UBM weights CC BY-NC 4.0). Public, consented, de-identified data only. No re-identification, no clinical or diagnostic claims, no group comparisons (ds007181's patient/control grouping and HMC's referral reasons are never used). No blocked host is used or worked around; nothing is emailed, submitted or posted.
