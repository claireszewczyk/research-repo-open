# W6 robustness under signal damage: pre-registration

Written 2026-12-17, before any real fit. Data are downloaded and the label-free prep (signal extraction, label-free epoch choice) is running. No features have been compared with labels on real data. The dry run used synthetic nights only. The SHA-256 of this file goes into `docs/00_hashes.txt` before the first real build or fit.

## Question

When the recording gets worse (noise, missing or mislabelled electrodes, cheap hardware, line noise, real artefacts, baseline wander), does frozen UBM hold its sleep-staging performance better than strong handcrafted features? Foundation models are sold on robustness. Earlier tests showed UBM's sleep information is mostly redundant with handcrafted features on clean data. The W5 meta-analysis left one lead: UBM's biggest wins were on nights where handcrafted features broke down. Damaging the signal on purpose tests that lead directly.

## What a skeptical foundation-model reviewer and an artefact-hunting signal engineer would insist on (folded in)

1. **The same damaged raw signal for every arm.** Damage is applied to the continuous whole-night EEG before any arm's preprocessing (`code/corrupt.py`), so the HAND filters and notch and the UBM processor see identical input.
2. **Robustness relative to each arm's own clean score**, plus absolute damaged kappa. A weaker arm has less to lose, so retention alone can flatter it. Absolute damaged kappa is reported as a check (boring twin T3).
3. **PERM on every UBM arm.** The UBM processor robust-scales each recording and clamps at ±20. That could make *any* network look robust. PERM-base runs under the identical processor.
4. **A robust handcrafted baseline (kill test K2):** median/IQR band powers over 2-s sub-windows (`lib.hand_robust`), z-scored per recording, added to HANDz. If cheap robust statistics close the gap, there's no foundation-model story.
5. **Per-recording z-scoring that is label-free:** every z arm uses all 48 selected epochs of the same recording under the same damage, ignoring labels.
6. **The processor's own filtering can hide damage (K4):** it band-passes 0.1–75 Hz, notches 50/60/100/120 Hz and clamps at 20 robust units. The clamped fraction is recorded per condition, line noise is analysed separately, and the primary is recomputed without line noise and without conditions where more than 1% of samples are clamped.
7. **No EOG/EMG features in any arm.** Damage is applied to EEG only, so EOG/EMG features would make every arm look robust. EOG/EMG of *another* night is used only as a source of real artefacts.
8. **Group-wise holdout:** 5-fold GroupKFold by night (one night per person in both labs). Every night is a test night in exactly one fold.
9. **Both probes:** logistic regression and a fixed-hyperparameter LightGBM. The primary probe is the one with the higher clean kappa for HANDz in that lab.

## Data (pre-flight checked)

| Lab | Source | Licence | Nights | EEG used | Labels |
|---|---|---|---|---|---|
| HMC | HF mirror `dronefreak/HMC-Sleep-Staging`, shards 0–2 (SN001–SN025 without SN014, 24 nights, the first 24 in card order) | CC BY 4.0 (`original/LICENSE.txt`) | 24 | F4, C4, O2, C3 (mastoid-referenced), low-passed at 35 Hz as in W5 | expert AASM, 30 s |
| ZAN | OpenNeuro ds007181 via S3, the first 20 PSG nights in subject order (sub-02 … sub-22, sub-03 has no PSG) | CC0 | 20 | F3, F4, C3, C4, O1, O2 (mastoid-referenced), as in W5 | manual AASM (W/N1/N2/N3/REM), 30 s |

- Pre-flight: file sizes match the S3 listing, labels sit in the per-night `events.tsv` (ZAN) or the parquet rows (HMC), and both labs were already used successfully in W5.
- ds007181 includes patients with zoster-associated neuralgia. No group or diagnostic analysis is done; group is never read.

## Pipeline

- Everything is resampled to 200 Hz once, then damaged.
- For each night, 48 epochs are chosen, evenly spaced over the scored record without looking at labels. Epochs with an invalid label are embedded but not scored.
- **HAND** is the W4/CHECK sleep feature set on the 30-s epoch (per-channel spectra, Hjorth, sleep-expert, coherence), computed after a 0.3 Hz high-pass and a 50/60 Hz notch. W6 change: a +1e-9 so that a zeroed channel gives finite values (identical otherwise).
- **HANDr** is robust HAND: medians and IQRs of 2-s sub-window log band powers, MAD amplitude and median line length.
- **UBM:** the universal_brain processor runs on the damaged whole-night recording. One 8-s window is centred in each epoch (onset + 11 s), with a token-mean readout from small, base and PERM-base (weights permuted within each tensor, seed 7).
  - W6 deviation from W5: one window per epoch, not two, for compute.
  - Small and base share the processor output (checked equal).
- **Arms (EEG only):** HAND, HANDz, HANDrz, HANDrob = HANDz + HANDrz, UBMs, UBMsz, UBMs+HANDz, UBM (base), UBMz, PERM, PERMz, UBM+HANDz, PERM+HANDz, UBMz+HANDz.
- **Probes:**
  - LR: StandardScaler + LogisticRegression(C = 0.5, balanced).
  - LGBM: 300 trees, learning rate 0.05, 15 leaves, min_child_samples 10, subsample 0.8, colsample 0.5, lambda 1, balanced.
  - Both are trained on clean training nights.

## Damage (applied to test nights' raw EEG in the main analysis; levels fixed in advance)

Parameters come from typical published ranges, set in `corrupt.py` before any fit.

| Type | Levels |
|---|---|
| noise | pink (1/f) noise at SNR 10, 5, 0, −5 dB per channel, re the channel's 0.3 Hz high-passed power |
| dropout | 1, 2, or all-but-one EEG channels zeroed (same zeroing for every arm; seeded per night) |
| swap (wrong electrode label) | one homologous L/R pair swapped; two front/back swaps; all channels deranged |
| hardware | down to 100 Hz and back; down to 64 Hz and back; 8-bit saturating ADC (range 1.5 × p99.9); 64 Hz + 8-bit |
| line | 50 Hz with slow ±30% amplitude modulation, at +10, 0, −10, −20 dB re EEG power |
| artefact | real EOG and chin EMG from the next night in the list (another person), added with propagation F 0.4 / C 0.15 / O 0.05 for EOG and 0.3 for EMG, × gain 0.5, 1, 2, 4 |
| wander | 0.5–2 Hz band-limited noise (70% common, 30% independent) at SNR 10, 5, 0, −5 dB |

Secondary conditions:
- white noise at 0 dB
- median filter (5 samples, 25 ms) applied after clean, pink −5, art ×4 and line −20
- common-average re-reference applied after clean, art ×4 and wander −5

## Metric

For arm a, lab L and the primary probe, take kappa pooled over all test epochs for each condition. Then:

- **Retention** R(a) = mean over the 7 types of (mean over that type's levels of κ(type, level)) / κ(clean).
  - This is the area under each type's degradation curve, relative to the arm's own clean score, averaged over types.
- **Absolute** A(a) = mean over all damaged conditions of κ.

## Hypotheses and primary test

- **D1** = R(UBM+HANDz) − R(HANDz)
- **D2** = R(UBMz) − R(HANDz), with UBM = UBM-base, the lessons' default encoder.

H1 (for each of D1 and D2): D > margin = **+0.02** (UBM keeps at least 2 percentage points more of its own clean kappa) in **both** labs.

- **Inference:** a bootstrap over nights (2000 resamples) of pooled-kappa confusion matrices. Per lab, p = P_boot(D ≤ 0.02). Across labs, intersection-union: p = max(p_HMC, p_ZAN). Holm across the two contrasts D1 and D2 at familywise α = 0.05 (one-sided).
- **Required alongside:** UBM beats PERM. E1 = R(UBM+HANDz) − R(PERM+HANDz) > 0 and E2 = R(UBMz) − R(PERMz) > 0, with bootstrap p < 0.05 in both labs.
- **Arm-swap permutation null:** 1000 reps per lab and contrast; per night, randomly swap which arm's predictions are which. Reported for every contrast.
- **Shuffled-label null:** 200 reps, LR, clean condition, HANDz and UBM+HANDz. Training labels are permuted, so kappa should be about 0 and the real kappa above the null's 95th percentile.

**Power** (normal approximation, one-sided α = 0.025, test H0: D ≤ 0.02, per-night SD of D assumed 0.06–0.10; HMC n = 24, ZAN n = 20):

| true D | SD 0.06 (both labs) | SD 0.08 | SD 0.10 |
|---|---|---|---|
| +0.04 | 0.12 | 0.05 | 0.02 |
| +0.06 | 0.77 | 0.42 | 0.22 |
| +0.10 | 1.00 | 0.99 | 0.92 |

The test is powered for a large robustness advantage (about +0.08 retention or more), not a subtle one. A NULL here rules out only a large advantage. The observed bootstrap SE will be reported.

**Second-dataset test:** built in. Each lab is analysed separately and both must pass. HMC is the first dataset and ZAN the second.

## Kill tests (applied to any contrast that passes)

- **K1 PERM:** if E (UBM − PERM retention) is not > 0 at p < 0.05 in both labs, the contrast is KILLED. That would mean robust scaling, clamping or the architecture explains it, not learning. D_perm = R(PERM arm) − R(HANDz) is reported.
- **K2 robust HAND:** if R(HANDrob) ≥ R(UBM arm) − 0.01 in both labs, it is KILLED, because cheap robust statistics close the gap.
- **K3 one type:** if dropping any single type makes the per-lab one-sided 90% lower bound of D fall to the margin or below in either lab, a pass is downgraded STRONG → WEAK. Per-type D is reported.
- **K4 processor clamping and notch:** recompute D without the line-noise type and without any condition whose mean clamped fraction is above 1%. If the per-lab 90% lower bound then falls to the margin or below in either lab, it is KILLED.

## Boring twins

- **T1 per-recording robust scaling:** the processor's RobustScaler re-normalises each damaged recording. Ruled out by HANDz (z-scored per damaged recording) and PERM (same scaler).
- **T2 the processor's 0.1–75 Hz filter, notch and ±20 clamp remove the damage before the network sees it:** HAND has its own 0.3 Hz high-pass and 50/60 Hz notch, so line noise is removed for both arms. K4 covers the clamp. Clamp fraction and processor-output RMS are reported per condition.
- **T3 lower-clean-score arms lose less:** absolute damaged kappa difference is reported, and a robustness claim needs it to agree in sign.
- **T4 more features, more redundancy:** UBM+HANDz has more dimensions, so one damaged channel matters less. Ruled out by HANDrob (also more dimensions) and PERM+HANDz (same dimensions).
- **T5 EOG/EMG or time of night:** not in any arm by design. Damage hits EEG only.
- **T6 artefact donor stage-correlated with target:** the donor is a different person and night, rolled by a seeded random offset.

## Predicted numbers (written before any real fit)

- **Clean kappa, primary probe:**
  - HMC: HANDz ≈ 0.68, UBM+HANDz ≈ 0.70.
  - ZAN: HANDz ≈ 0.65, UBM+HANDz ≈ 0.66.
- **Retention:** HANDz ≈ 0.70, UBM+HANDz ≈ 0.71, UBMz ≈ 0.68, PERM+HANDz ≈ 0.70.
- **D1 ≈ +0.01** (95% CI about −0.03 to +0.05) and **D2 ≈ −0.02**. Prediction: **NULL** for both. PERM degrades about as gracefully as UBM.
- **Per type:**
  - Line noise costs both arms under 0.02 (the notch removes it).
  - Dropout of all but one channel and full swap hurt both arms most (−0.2 to −0.4 kappa).
  - Pink −5 dB hurts HAND's spectral features more than UBM. This is the one place UBM could gain.

## Verdict rules

- **STRONG:** at least one of D1/D2 passes (Holm, both labs, UBM > PERM), no kill test fires, and K3 doesn't downgrade.
- **WEAK:** passes but K3 downgrades it, or passes in one lab only, or the point estimate is ≥ margin in both labs with the CI failing.
- **KILLED:** passes the primary but K1, K2 or K4 fires.
- **NULL:** otherwise.

## Secondary (reported, not part of the verdict)

- each type alone
- absolute kappa
- trained-on-corrupted, where the probe is trained on clean plus every damaged version of the training nights
- robust tricks (median filter, common average)
- UBM-small arms
- the LR vs LGBM agreement
