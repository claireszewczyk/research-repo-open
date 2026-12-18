# W3 cross-lab human sleep: pre-registration

Written 2026-12-16 before any full download, any model fit, or any comparison of UBM with HAND on real data. Only the pre-flight (docs/01_preflight.md: one night per lab, stage-key physiology and file integrity) was looked at. The SHA-256 of this file, premortem.md, 01_preflight.md and the build code is in docs/00_hashes.txt.

**Question.** CHECK home-turf found that UBM-small + HAND beat HAND by +0.041 kappa on 5-stage sleep staging within one dataset (ds005555, 40 people, 5-fold by person). Does any gain of that kind survive when the test lab is one the models never saw?

## 0. Design changes from the brief (made before hashing)
- **D0. Sleep-Accel is replaced as a lab.** dronefreak/Sleep-Accel (ODC-By, so licence-OK) contains Apple Watch acceleration and heart rate with PSG stage labels, and **no EEG**. Neither UBM nor an EEG HAND set can stage it. Its R&K N3/N4 → N3 merge rule is still recorded (docs/01_preflight.md §2), but no EEG lab here uses N4. The third lab is ds007181 (ZAN, China; a starred pair with BOAS in second_dataset_pairs_v3), and **ds005207 (SURREY, UK) is added as a fourth lab**, giving four independent labs on three sites' worth of hardware.
- **D1.** BOAS gives one night per person (the lowest sub-number per pid), 100 nights.
- **D2.** Compute budget: every third scored epoch per night (a per-night offset from crc32(lab/unit) mod 3), capped at 400 per night (evenly thinned if more). This keeps the natural stage mix and the time-of-night structure. HAND context features use all epochs of the night.
- **D3.** The "CHECK readout and model setup" verdict was not in Drive when this was written (searched 2026-12-16 ~20:55 UTC). So token-mean is the primary readout, and per-channel token means concatenated (4 × 384) is the pre-registered secondary readout.

## 1. What a skeptical foundation-model reviewer and an artefact-hunting signal engineer insist on (and how it's folded in)
Reviewer:
1. Compare against a *strong, expert* HAND with a tuned non-linear model, not a weak baseline. → HAND = 130 expert per-epoch features (band powers incl. slow-oscillation band, relative powers, 5 ratios, SEF50/90/95, spectral entropy, Hjorth, line length, skew, kurtosis, spindle count, AASM-style slow-wave count and amplitude per EEG channel; EOG slow/REM-band power, steep-deflection fraction, EOG-EEG low-frequency correlation; chin EMG 10-35 Hz power) + the same features robust-z-scored within each night + a ±2-epoch rolling mean of the z features (context), 390 dims in all. Model = best of tuned gradient boosting and tuned logistic, chosen by inner leave-lab-out CV.
2. "Adds to HAND" rather than "beats HAND". → primary test is UBM+HAND vs HAND.
3. Holdout by lab, never by epoch. → leave-one-lab-out (LOLO). Hyper-parameters are tuned only on the training labs, with inner leave-lab-out.
4. A random-weights control under identical preprocessing. → PERM (each weight tensor permuted, seed 7), embedded from the very same processor input.
5. Multiplicity and a real null. → Holm over the three confirmatory tests, plus a 200-rep shuffled-label null.
6. Power stated in advance (§6).

Signal engineer:
1. Filter settings, sampling rate and reference fingerprint labs. → common 0.3-35 Hz pass band for every lab (HMC has 35 vs 128 Hz low-pass recordings); EMG only in 10-35 Hz; unfiltered rerun as kill test K4; lab-ID probe K1.
2. Per-recording scaling and gain. → each night goes through the processor as its own recording (never concatenated). HAND keeps absolute level (log powers in µV²) and also gets within-night z-scores.
3. Clinical populations and scorer conventions differ (HMC patients, ZAN neuralgia patients, BOAS general population, SURREY healthy ad-lib 12-h nights). → results are reported per held-out lab, and the replication rule needs the gain in ≥3 of 4 labs.
4. Time of night is a free stage predictor (N3 early, REM late), and night-level context may give UBM "free" information. → K2 adds time-of-night to both arms and tests within-night.
5. Class balance changes kappa. → both arms use the same class weighting and the same epochs. Per-lab stage mixes are reported.

## 2. Boring twins and how each is ruled out
| twin | what it says | how it's ruled out |
|---|---|---|
| T1 spectral power | UBM only re-encodes band power that HAND already has | The primary test is UBM *on top of* an expert spectral + event HAND with a tuned GBM. A gain means information beyond HAND. |
| T2 extra random dimensions | any 384 extra dims (or extra regularisation) lift the model | K3: PERM+HAND vs HAND gain must be smaller than UBM+HAND's (CI of the difference excludes 0) |
| T3 lab fingerprint | UBM features encode the lab or hardware and the model learns lab-specific label priors | LOLO makes lab-specific priors unusable on the held-out lab. K1 measures whether UBM carries more site information than HAND (a flag, not a pass). |
| T4 filter setting | high-frequency content differs between labs and HMC sub-groups | primary pipeline is 35 Hz low-passed everywhere. K4 unfiltered rerun; HMC 35- vs 128-Hz subgroup gain reported |
| T5 time of night | UBM picks up drift or slow trends that track time since lights-off | K2: add elapsed hours and fraction of night to both arms. The gain must survive pooled and within nights |
| T6 recording-level scaling | the processor's whole-night robust scaling leaks the night's stage mix | Applies to UBM only. Still, the HAND night-z features use the same kind of information (night median/IQR), so both arms have night-level normalisation. A gain from UBM must exceed that. |
| T7 label noise or chance | the gain is a fluke of one split | paired night-level permutation test, night-cluster bootstrap, 200-rep shuffled-label null, gain needed in ≥3/4 held-out labs |

## 3. Hypotheses (confirmatory family, Holm-corrected at α = 0.05, one-sided)
- **H1 (primary).** Pooled LOLO Cohen's kappa of UBM+HAND > HAND.
- **H2.** UBM alone > HAND alone (reported alongside; expected to fail).
- **H3.** UBM alone > PERM alone.

Pooled kappa = Cohen's kappa over the out-of-lab predictions for every held-out epoch of all four LOLO folds together (each lab is predicted by a model trained on the other three).

## 4. Data and features (fixed)
- Labs: BOAS 100 nights, HMC 151, ZAN 59, SURREY 20. Stages AASM W/N1/N2/N3/REM; N4 → N3; anything else (movement, artefact, unscored, disconnected, partial final epoch) dropped.
- EEG: F4, C3, C4, O2 (mastoid refs as recorded; ZAN resampled 1024 → 256 Hz on load).
- UBM: `load_encoder("small", device="eeg")` + `load_processor` on the whole night as one recording. Primary pipeline: a 35 Hz FIR low-pass (MNE `filter_data`) is applied before the processor. For each 30-s epoch, two 8-s windows at onset+7 s and onset+15 s are embedded and averaged (the CHECK home-turf layout). Primary readout: mean over all tokens (384). Secondary: per-channel token means (tokens are channel-major, 4 × 16 half-second tokens), concatenated (1,536).
- PERM: the same processor output through the permuted encoder (seed 7).
- HAND: §1, computed on the 0.3-35 Hz µV signal at 100 Hz (EMG 10-35 Hz at native rate). The unfiltered variant (K4) uses a 0.3 Hz high-pass only.
- Features are cached once per night (code/build.py, fresh process per night).

## 5. Models, holdouts and statistics
- Outer: leave-one-lab-out, 4 folds.
- Candidate families per arm: (a) StandardScaler + multinomial logistic regression, class_weight='balanced', C ∈ {0.01, 0.1, 1}; (b) HistGradientBoosting (max_iter 300, early stopping on 10%, learning_rate 0.1, max_leaf_nodes ∈ {15, 31}, l2 1.0, class_weight='balanced').
- Tuning: inner leave-one-lab-out over the three training labs, on a subsample of ≤ 60 epochs per night, scored by pooled inner kappa. The winner is refit on all training-lab epochs. This is done separately for every primary arm (HAND, UBM, PERM, UBM+HAND, PERM+HAND) and every outer fold. Kill-test and secondary arms reuse the family and hyper-parameters chosen for their parent arm in that fold (HAND+T, HAND_u → HAND's; UBM+HAND+T, UBM_u+HAND_u, UBMpc+HAND → UBM+HAND's), to save compute.
- Tests: Δ = κ(A) − κ(B) on the same epochs. One-sided p from a paired night-level permutation test (2,000 reps: per night, swap the two arms' predictions with prob ½). 95% CI from a night-cluster bootstrap stratified by lab (2,000 reps). Holm over H1-H3.
- Per-lab κ and Δ are reported for every held-out lab.
- **Shuffled-label null (≥200 reps).** Within each night, the selected epochs' stage sequence is circularly shifted by a random offset (at least 10% of its length), which keeps stage proportions and autocorrelation but breaks the alignment with the signal. LOLO with shrinkage LDA (fixed, for compute) on HAND and on UBM+HAND, 200 reps. The real-label LDA Δ is computed the same way. p_null = (1 + #{null Δ ≥ real Δ_LDA}) / 201. The null κ distributions are also reported (they should sit near 0).
- **Secondary (not in the Holm family; Holm within each block):** per-stage F1 for UBM+HAND vs HAND (all 5; N1 and REM are the ones of interest), with bootstrap CIs; the per-channel readout UBMpc+HAND vs HAND; macro-F1 and balanced accuracy for each arm.

## 6. Power
CHECK home-turf gives a paired UBM+HAND − HAND kappa difference of +0.041 with 95% CI [+0.024, +0.060] over 40 people. That's SE ≈ 0.009, so per-person SD of the difference ≈ 0.059. Cross-lab heterogeneity should inflate that, so I assume a per-night SD of 0.10 (sensitivity at 0.059 and 0.15). With N = 330 nights, SE of the mean difference = SD/√330. The worst Holm step is one-sided α = 0.05/3 (z = 2.13).
- SD 0.059 → SE 0.0032 → power for Δ = +0.02 ≈ Φ(6.2 − 2.13) > 0.999
- SD 0.10 → SE 0.0055 → power ≈ Φ(3.64 − 2.13) = 0.93
- SD 0.15 → SE 0.0083 → power ≈ Φ(2.42 − 2.13) = 0.61

So a true gain of about +0.02 is detectable with ≥ 0.9 power unless cross-lab per-night noise is over 1.5× the home-turf level. The smallest held-out lab (SURREY, 20 nights) is underpowered alone, so per-lab results are descriptive and the replication rule uses only the sign.

## 7. Kill tests (fixed rules)
- **K1 site fingerprint.** Logistic regression (standardised, C = 1, class-balanced), 5-fold CV grouped by night, predicting the lab from (a) UBM token mean and (b) the full HAND (390). Up to 60 epochs per night. Balanced accuracy. Also repeated within N2 epochs only. **Flag** if BA(UBM) − BA(HAND) ≥ 0.05. A flag blocks STRONG.
- **K2 time of night.** Add T = [hours since first scored epoch, fraction of the scored night] to both arms (HAND+T, UBM+HAND+T). **Kill** if H1 is significant but Δ_T < 0.5 × Δ1, or Δ_T's 95% CI includes 0. **Within nights:** per-night κ for each time-controlled arm, mean per-night Δ_T with a sign-flip permutation p (2,000). Kill if the mean per-night Δ_T ≤ 0.
- **K3 PERM.** Δ_P = κ(PERM+HAND) − κ(HAND). **Kill** if the bootstrap 95% CI of Δ1 − Δ_P includes 0.
- **K4 filter.** Δ_U = κ(UBM_u+HAND_u) − κ(HAND_u) without the common 35 Hz low-pass. **Kill** if H1 is significant and Δ_U ≤ 0. **Flag** (blocks STRONG) if Δ_U's CI includes 0. Also report Δ1 in the HMC 35 Hz vs 128 Hz subgroups. **Flag** if the subgroup difference's CI excludes 0.
- **K5 null.** If p_null ≥ 0.05 the result can't be better than NULL.

## 8. Verdict rules
- **BLOCKED:** fewer than 3 labs usable.
- **NULL:** H1 not significant after Holm, or Δ1's 95% CI includes 0, or K5 fails.
- **KILLED:** H1 significant but K2 or K3 kills, or K4 kills.
- **STRONG:** H1 significant, Δ1 ≥ +0.020, Δ1 > 0 in ≥ 3 of 4 held-out labs including HMC, no kill, no flag (K1, K4).
- **WEAK:** H1 significant and not killed, but misses one or more STRONG conditions.

## 9. Predictions (written before seeing data)
| quantity | predicted |
|---|---|
| κ HAND (pooled LOLO) | 0.64 |
| κ UBM | 0.60 |
| κ UBM+HAND | 0.655 (Δ1 ≈ +0.015) |
| κ PERM | 0.42; PERM+HAND Δ_P ≈ 0.000 |
| Δ1 per lab | positive in 3 of 4 (SURREY the most likely to flip) |
| per-stage F1 gain | N1 +0.02, REM +0.01, others ~0 |
| K1 lab-ID BA | UBM 0.93 vs HAND 0.90 (no flag) |
| K2 Δ_T | ≈ +0.012 |
| K4 Δ_U | ≈ +0.015 |
| null κ | ≈ 0.00 ± 0.01 |
| **verdict** | **WEAK** (a real but sub-0.02 cross-lab gain) |
