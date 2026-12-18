# Preregistration: W4 sleep onset base

Written on 2026-12-17, after checking that the data are reachable and labelled (one plumbing night per dataset was built to test the code; no model was fitted and no label-vs-feature number was looked at). Its SHA-256 is in `docs/00_hashes.txt`. Every later change goes in `docs/deviations.md`, dated, and says whether it was made before or after seeing results.

## Question
Does the frozen UBM **base** encoder add information that expert handcrafted sleep features miss, for telling **wake (W) from light sleep (N1)** in 30-s epochs, within one lab at a time, with people held out?

This is a confirmatory test of the CHECK readout hint (BOAS N1-vs-rest AUC 0.818 small -> 0.855 base). BOAS (ds005555) is **not** used.

## Data (public, consented, de-identified)
- **Primary: OpenNeuro ds007181** (CC0, S3). 59 PSG nights from 59 adults (32 controls, 27 zoster-associated neuralgia; group is ignored, no clinical claims). AASM stages by majority vote of 3 scorers. 19 EEG channels referenced to the mastoids, E1/E2 EOG, chin EMG, 1024 Hz. All 59 nights have >= 13 W and >= 31 N1 epochs.
- **Second lab: HMC** (Haaglanden Medisch Centrum, The Hague; CC BY 4.0) via the approved Hugging Face mirror `dronefreak/HMC-Sleep-Staging`, data shards only. Clinical referrals; no clinical claims. EEG F4-M1, C4-M1, C3-M2, O2-M1, E1/E2, chin EMG, 256 Hz, technician AASM scoring. To hold the filter setting fixed, only the **35 Hz low-pass** recordings are used, from shards 00, 02, 05, 06, 07, 10, 14, 16, 17 (chosen for having the most 35 Hz recordings, before any analysis), keeping recordings with >= 10 W and >= 10 N1 epochs: **52 nights**. Analysed separately, never pooled with ds007181.
- Each night is a different person in both sets (the ds007181 participants table and the HMC card), so night = subject.

## Epochs
- 30-s scored epochs fully inside the recording.
- Per night: all W (random 150 if more) and all N1; every epoch within -10..+10 epochs of a **sleep-onset transition** (an N1 epoch preceded by >= 4 W epochs); and a random 20 each of N2, N3 and REM for the 5-stage secondary. The random draws are seeded by the recording id.
- Inverse sampling weights (stage count / selected count) are stored for the 5-stage F1.

## Signals and arms
- **HAND** (computed on every scored epoch of the night): per-channel log and relative band powers (delta..gamma, sigma), 1/f slope and offset, Hjorth, line length, spectral entropy, SEF90, peak alpha frequency, skew, kurtosis (home-turf set), coherence (all-pair mean + homologous pairs), plus a sleep block: occipital alpha and alpha ratios, **alpha attenuation** within the epoch (last vs first 10 s, min and range over 5-s pieces), central **theta** and theta/alpha, **vertex-wave proxies** (0.5-6 Hz central peak-to-peak per second, negative peaks, sharp-transient fraction, kurtosis), central SEF50/SEF95, **EOG** (E1, E2 and E1-E2 power at 0.1-0.6 Hz slow eye movements, 0.6-2, 2-5, 5-15 Hz; E1/E2 correlation at 0.1-0.6 and 1-5 Hz; eye velocity), **EMG** (log power 10-100 Hz, 10th percentile and median of 1-s power, burst range). EEG channels for HAND: ds007181 Fp1, Fp2, F3, F4, C3, C4, O1, O2, Cz; HMC F4, C4, C3, O2. Level (absolute log power) and duration are in HAND by construction.
- **HANDz**: HAND z-scored per recording using the mean and SD over **all** scored epochs of that night (label-free).
- **UBM**: official `load_processor` on each whole night separately (200 Hz, 0.1-75 Hz, notch, recording-level robust scaling), one 30-s window per epoch. Input channels: ds007181 Fp1, Fp2, F3, F4, C3, C4, O1, O2; HMC F4, C4, C3, O2. Encoders: **UBM-small**, **UBM-base**, **PERM-base** (base with every weight tensor permuted, seed 7, as round 1).
- **Readouts**: (a) **token mean** over all channel x time tokens + logistic regression; (c) **attention pooling** for base and PERM-base: 4 learned queries over channel x 5-s token groups (each channel's 60 half-second tokens averaged in 6 groups), LayerNorm, dropout 0.1, linear; 30 epochs AdamW (CHECK readout settings). For "+HANDz" the HANDz vector is concatenated to the pooled vector before the final linear layer.
- Linear models: StandardScaler + logistic regression, class_weight balanced, C in {1e-3, 1e-2, 1e-1, 1, 10} chosen by inner 3-fold subject-grouped CV (pooled AUC) on the training subjects only.

## Cross-validation and metric
- Outer 5-fold subject-grouped CV (fixed permutation of subjects, seed 0). Every epoch's score comes from a model that never saw its night.
- Training epochs for wake vs N1: W and N1 epochs of training subjects.
- **Metric: within-night AUC** (W vs N1) on out-of-fold scores, averaged over nights. Per-night offsets cannot help.

## Hypotheses and tests
**Primary (H1), in each dataset:** AUC(UBM-base token mean + HANDz) - AUC(HANDz) > 0.
- Test: one-sided paired sign-flip permutation test over nights (10,000 flips) on the per-night AUC differences. 95% CI by night bootstrap (5,000).
- **Holm** across the two datasets. **Pass in a dataset** = Holm-adjusted p < 0.05 **and** mean gain >= +0.010 **and** shuffled-label null p < 0.05.
- **Shuffled-label null** (200 reps per dataset): W/N1 labels permuted within each night (per-night counts kept), both models refitted with the C chosen in each outer fold of the real run, gain recomputed. p = (1 + #null >= observed) / 201.
- **H1 passes only if both datasets pass.**

**Secondary (Holm across the 4 tests: S1 and S2 in each dataset; reported whatever H1 does):**
- **S1 onset timing.** For each transition, out-of-fold P(N1) from the W-vs-N1 models HANDz and base+HANDz over epochs -10..+10. Each model's threshold is set so 10% of wake epochs outside any transition window exceed it (matched false-alarm rate, pooled over nights). Latency = first epoch k at which the score is above threshold at k and k+1 (k = 11 if never). Per night, mean latency difference (HANDz - base+HANDz; positive = base earlier). One-sided Wilcoxon signed-rank over nights with >= 1 transition.
- **S2 N1 F1 in 5-stage staging.** Multinomial logistic regression (same CV and C grid; inner score macro one-vs-rest AUC) on W/N1/N2/N3/REM using the sampled 5-stage epochs, HANDz vs base+HANDz. Per-night N1 F1 with inverse-sampling weights. One-sided sign-flip test on per-night differences.

**Descriptive arms (no test):** HAND, HANDz, small, base, PERM-base alone; small+HANDz, PERM-base+HANDz; attention base / PERM-base, alone and +HANDz; pooled (not within-night) AUCs; mean gain per dataset for every arm.

## Kill tests
See `docs/premortem.md` (K1-K6 and lab ID); fixed there before any result and copied here by reference. Rich blocks used by K3/K4:
- **Rich peripheral block (K3):** EOG E1, E2, E1-E2 log power in 0.5 Hz bins from 0.1 to 15 Hz (Welch, 10-s segments), EMG log power in 10 Hz bins 10-100 Hz, and EMG 1-s power percentiles 10/25/50/75/90, all z-scored per recording. EOG-only and EMG-only models use HANDz's EOG and EMG features plus this block.
- **Rich alpha block (K4):** log power in 0.5 Hz bins 7-14 Hz in every HAND EEG channel, alpha/theta and alpha/delta in every channel, occipital minus frontal alpha, all z-scored per recording. The alpha-only model uses this block plus HANDz's alpha features.
- **Time features (K5):** hours since recording start and fraction of the night, with squares. Time-matched pairs: within each night, each N1 epoch is paired with the nearest unused W epoch within 30 min; within-night AUC on the pairs only, from the same out-of-fold scores.
- **Eye-channel removal (K2):** UBM-base on ds007181 F3, F4, C3, C4, O1, O2 (no Fp1/Fp2); HMC C4, C3, O2 (no F4). Same pipeline otherwise.
- **Lab ID:** ds007181's UBM-base on HMC's channel set (F4, C4, C3, O2) vs HMC's UBM-base; logistic regression, nights held out, balanced accuracy; HAND per-channel block on the same 4 channels as the comparison.

## Verdict rules
- **STRONG**: H1 passes in both datasets, no kill test fires, and at least one secondary passes after Holm.
- **WEAK**: H1 passes in both with no kill test firing but no secondary passes; or H1 passes in one dataset only and no kill test fires there.
- **NULL**: H1 fails in both datasets.
- **KILLED**: H1 passes (in one or both) but a kill test fires.
- **BLOCKED**: the data could not be obtained or labels were unusable.

## Power
Per-night AUC-difference SD is unknown; past within-lab gains were +0.02 to +0.06. With 59 and 52 nights, one-sided alpha 0.05:

| SD of per-night gain | power for +0.02, n=59 / 52 | power for +0.01, n=59 / 52 |
|---|---|---|
| 0.02 | 1.00 / 1.00 | 0.99 / 0.98 |
| 0.03 | 1.00 / 1.00 | 0.82 / 0.78 |
| 0.04 | 0.99 / 0.98 | 0.61 / 0.56 |
| 0.05 | 0.92 / 0.89 | 0.46 / 0.42 |

So the test is well powered for the realistic +0.02 and only moderately for +0.01 (the minimum gain we count).

## Predicted numbers (my guesses before any result)
| quantity | ds007181 | HMC |
|---|---|---|
| within-night AUC, HANDz | 0.88 | 0.86 |
| UBM-base alone | 0.84 | 0.82 |
| UBM-small alone | 0.82 | 0.80 |
| PERM-base alone | 0.78 | 0.76 |
| gain base+HANDz over HANDz | +0.008 | +0.006 |
| gain PERM-base+HANDz | +0.003 | +0.002 |
| S1 onset shift (epochs) | 0.2 earlier | 0.1 earlier |
| S2 N1 F1 change | +0.01 | +0.01 |

Probabilities: H1 passes in both 20%; in one only 20%; NULL 60%. If it passes, I expect K2 or K3 (eye movements) to be the most likely to fire. Most likely verdict: **NULL**.

## Compute plan
CPU only (4 cores, 16 GB). One fresh process per night writes `cache/<ds>/<night>.npz` atomically; reruns skip finished nights. Raw files are deleted after caching. About 5-6 min per ds007181 night and 2.5 min per HMC night.

## Rules
Non-commercial research (UBM weights CC BY-NC 4.0). No re-identification, no clinical or diagnostic claims, no group comparisons. No blocked host is used; nothing is emailed or posted.
