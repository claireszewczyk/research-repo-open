# Pre-registration: W6 music-listening matching

Session test: can frozen UBM embeddings of a few seconds of EEG pick out which song (T1), and which moment of a held-out song (T2), was playing, better than standard handcrafted/envelope-tracking decoders? Direction 3 of wave 6: tasks where handcrafted baselines are weak.

Hashed into docs/00_hashes.txt before any label-dependent fit. Only label-free steps ran beforehand: download, per-file preprocessing, the audio features and the pre-flight checks listed below.

## 1. Data (pre-flight done before hashing)

**Primary: MUSIN-G, OpenNeuro ds003774 (CC0, S3).**
- 20 participants, 12 songs each (different genres), passive listening with eyes closed, 128-ch EGI HydroCel (Cz reference = E129).
- ses-N holds song N: one file per song per participant, with the song starting 10.0 s into the file.
- Pre-flight:
  - All 240 files are present. For every file, file length − WAV duration is 10.03 to 10.06 s.
  - In sub-001 the session files are exact crops of the continuous source recording (r ≈ 1.00, runner-up ≈ 0.12) starting exactly 10.0 s before the stimulus marker, and each block's length matches the WAV to within 0.06 s.
  - For the other 19 participants the `sourcedata/` continuous file does **not** match that participant's session files (r ≈ 0.1; sampling rates follow a different pattern). I did not cross-match files between participant ids, because that would be person-matching. sourcedata is unused beyond sub-001's alignment check.
- Audio of all 12 songs is included (Code/ESongs/*.wav, 8 kHz stereo), so T2 is co-primary.
- Sampling rate is 250 Hz (9 participants) or 1000 Hz (11); everything is resampled to 200 Hz.
- Song order: the source event files show randomised orders, but the per-file order is unknown for 19/20 (see above). Order is controlled by kill test K4 (drift proxy).

**Second dataset (exploratory): Daly et al., OpenNeuro ds002721** (dataset_description says CC0; README says CC BY 4.0, which I record as the binding licence).
- 31 participants, 19-ch 10-20, 1 kHz, 20-s film-music clips with clip codes 301-360 in the events.
- Only 6 clips were heard by 12 or more participants (303:22, 332:19, 340:16, 306:15, 355:15, 360:12), one trial each.
- **Contamination flag:** UBM's release config lists `Daly2020Neural` in the extended EEG pretraining corpus (self-supervised, no stimulus labels). This dataset therefore can't carry the verdict. It is reported as exploratory only.
- No audio (an external host), so T1 only.

**Licences:**
- UBM weights: CC BY-NC 4.0 (non-commercial; encoder only; CPU).
- AST audio model `MIT/ast-finetuned-audioset-10-10-0.4593`: BSD-3-Clause (HF card).
- The songs are commercial recordings shipped inside the CC0 dataset. I only compute features from them and never redistribute audio.

## 2. Preprocessing (identical for every arm)

- Per file: rename E129→Cz, GSN-HydroCel-129 montage, average reference over all 129 channels.
- Keep 32 channels: the unique nearest GSN electrode (Hungarian on direction) to each of 32 standard 10-20 sites. This is the same for everyone and is chosen for CPU speed: base runs at 3.8 windows/s with 32 channels vs 1.6 with 64.
- Windows: 8 s, hop 4 s, from song onset (file second 10.0) while the window lies inside the song. That gives about 340 windows per participant.
- **UBM input:** the official processor on each whole file (one recording per call; its own filters and robust scaling), at those starts. Tokens: 16 time patches × 32 channels.
  - Readouts: `mean` (all tokens), `t4` (channel-mean in four 2-s groups, 4·D), `h1` (first-4-s mean, for T2).
  - Sizes small (D = 384) and base (D = 768).
  - **PERM** = the same encoder with every parameter tensor permuted, seed 7, under identical preprocessing.
- **HAND signals:** µV, 0.5-95 Hz, notch 50 (and 100 at 1 kHz), resampled to 200 Hz.
  - `pc8`: the 23 per-channel features of the project's HAND set (band powers incl. 1-8 Hz, relative powers, 1/f slope/offset, Hjorth, line length, spectral entropy, SEF90, peak alpha, skew, kurtosis) per 8-s window: 32 × 23 = 736.
  - `pc4`: the same on the first 4 s.
  - `ts10`: the 1-8 Hz band-limited sensor time series at 10 Hz for the 4-s segment (32 × 40).
- **ENV (envelope tracking, backward TRF):**
  - A ridge decoder from 1-8 Hz EEG at 50 Hz (32 ch × lags 0-250 ms = 13 lags) to the song's broadband envelope (|Hilbert|^0.6, 1-8 Hz, 50 Hz). It is fitted on training participants' song periods only (alpha by inner leave-participant-out CV over {1e1 … 1e6}).
  - ENV features for training windows are cross-fitted: each training participant gets a decoder trained on the other training participants, reusing the outer alpha.
  - For each window, the reconstructed 8-s envelope is correlated with every 8-s segment of each of the 12 songs (0.1-s steps).
  - ENV features = the max and the mean correlation per song (24).
  - HAND-TRF = argmax over songs of the max correlation (a classifier-free decoder).
- **Normalisation (label-free):**
  - `z` = per-participant z-score over all windows of all 12 of that participant's files (the 12 files are one session; per-file z would delete the song mean by construction, so it is reported only as a sensitivity check).
  - Never label-balanced.

## 3. Tasks, arms and classifiers

**T1, song identification (12-way).**

HAND family:
- HAND = pc8 + ENV
- HANDz = z(pc8) + ENV
- HAND-TRF (no classifier)

UBM family (each with its PERM twin):
- UBM-small-mean, UBM-base-mean, UBM-small-t4, UBM-base-t4
- UBMz-small-mean, UBMz-base-mean
- UBM-base-mean + HANDz

Classifiers:
- LR: standardise, multinomial logistic regression, C ∈ {1e-3, 1e-2, 1e-1} chosen by inner 3-fold GroupKFold over training participants.
- GBM: LightGBM, fixed a priori, num_leaves 15, lr 0.05, 200 trees, feature_fraction 0.2, bagging 0.8, min_data_in_leaf 20, max_bin 63, one thread per fit (parallelism comes from separate processes; multi-threaded fits stalled under CPU contention in timing tests).

Metric: per-participant balanced accuracy (chance 1/12 = 0.083).

CV: within a half, 5-fold GroupKFold by participant (2 test participants per fold, seed-fixed fold assignment). Participants are never split; no random windows.

**Halves** (seed 2026): A = {1, 2, 3, 7, 10, 13, 14, 15, 16, 19}, B = {4, 5, 6, 8, 9, 11, 12, 17, 18, 20}.

**Selection** (direction A→B): the best UBM (arm, classifier) and the best HAND (arm, classifier or TRF) are chosen by mean balanced accuracy in half A's CV, frozen, then confirmed in half B's CV. Direction B→A is the mirror. The 20-participant 5-fold CV is descriptive.

**T2, moment retrieval, zero-shot across songs AND participants.**
- Song folds (seed 2027): {3, 5, 8}, {6, 11, 12}, {1, 4, 10}, {2, 7, 9}.
- For each song fold f and half direction: train a ridge map (RidgeCV, alphas 10^0…10^6, standardised X and Y) from brain features to audio features on the training half's participants and the 9 training songs. Test on the other half's participants and the 3 held-out songs. That makes 8 runs; every participant is a test participant for all 12 songs exactly once.
- Each test 4-s brain segment is scored against 50 candidates: the true 4-s audio segment plus 49 distractors drawn (seed 11) from the 3 held-out songs, excluding the same song within ±8 s.
- Score: Pearson r between predicted and candidate audio features (target space standardised with training stats).
- Metric: rank accuracy = fraction of distractors scored below the truth (chance 0.5), averaged per test participant. Top-1 (chance 0.02) is secondary.
- Audio targets: AST (patch-token mean of the last hidden state, PCA to 64 fitted on training songs) is **primary**. Secondary targets:
  - MEL: 32 log-mel bands, mean + std
  - ONSET: onset-strength envelope at 10 Hz, 40 values
- Brain arms (fixed, no selection):
  - UBM-base-h1 and its PERM twin
  - HAND-T2 = pc4 + ts10
  - HANDz-T2 = z(pc4 + ts10)
  - UBM-base-h1 + HANDz-T2

## 4. Hypotheses and primary tests

- **H1 (T1):** the best UBM arm beats the best HAND arm by ≥ 0.02 balanced accuracy, with held-out participants.
- **H2 (T2):** UBM-base-h1 beats HANDz-T2 by ≥ 0.02 rank accuracy on the AST target, zero-shot across songs and participants.

Primary p-values, all one-sided:
- T1, per direction (A→B, B→A); test unit = the 10 confirmation participants; exact sign-flip test (1,024 flips):
  - **P1**: mean(BA_UBM − BA_HAND − 0.02) > 0.
  - **P2**: mean(BA_UBM − BA_PERM) > 0, where PERM is the same arm and classifier with permuted weights.
  - **P3**: UBM above a shuffled-label null. 200 reps; in each, the 12 song labels are permuted across each training participant's files (recording-level), the identical CV is rerun and the mean confirmation balanced accuracy recorded. p = (1 + #null ≥ obs) / 201. To keep it CPU-feasible, in null reps the LR C is fixed to the modal C chosen in the observed confirmation run (GBM is fixed anyway), and ENV features are recomputed per rep only if the selected arm contains ENV.
- T2; test unit = 20 test participants; sign-flip test with 100,000 random flips:
  - **P4**: mean(RA_UBM − RA_HANDz − 0.02) > 0.
  - **P5**: mean(RA_UBM − RA_PERM) > 0.
  - **P6**: UBM above a null. 200 reps; training audio targets are circularly shifted within each training song by a random offset of ≥ 8 s, the ridge is refitted and the mean rank accuracy recomputed.
- **Holm** correction across all 9 primary p-values (P1-P3 × 2 directions, P4-P6), family-wise α = 0.05.

**Power** (results/power_sim.txt; simulation, SD of per-participant difference about 0.028):
- With 10 confirmation participants, a true T1 gain of +0.06 gives power 0.82 at the strictest Holm step (α = 0.0056), and 0.99 at α = 0.05.
- A gain of +0.04 gives only 0.23 / 0.67.
- So this test can detect a large UBM advantage but not a small one. A NULL here does not rule out a +0.02 to +0.04 gain.

## 5. Verdict rules

- **STRONG:**
  - T1: P1-P3 pass Holm in both directions, or
  - T2: P4-P6 pass Holm,
  - and no kill test fires, and K5 doesn't downgrade.
- **WEAK:**
  - T1 passes in one direction only, or
  - the T2 point estimate is ≥ 0.02 with uncorrected p < 0.05 on P4-P6, or
  - STRONG downgraded by K5.
- **NULL:** none of the above.
- **KILLED:** a primary pass is explained by a kill test.

The mechanical call stands even if I don't like it.

## 6. Kill tests (run whatever the primary outcome; thresholds fixed now)

- **K1 PERM:** BA_UBM − BA_PERM ≤ 0.01 (or P2 fails) → no UBM claim; KILLED if P1 passed.
- **K2 Loudness:**
  - LOUD-BRAIN arm = ENV (24) + per-channel broadband 1-45 Hz log power (32), with the best classifier.
  - If BA_LOUD ≥ BA_UBM − 0.01 → KILLED.
  - Reported for context: an audio-only classifier on the window's loudness/tempo profile (8 one-second log-RMS values, mean onset strength, local tempo).
- **K3 Muscle/eye:**
  - (a) EMG arm (30-45 and 55-95 Hz log power, 64 features): if BA_EMG ≥ BA_UBM − 0.01 → KILLED.
  - (b) Re-embed the best UBM size with the 14 fronto-temporal channels removed (Fp1, Fp2, AF3, AF4, F7, F8, T7, T8, FC5, FC6, CP5, CP6, P7, P8; 18 left) and refit the best UBM and best HAND arms. If Δ(UBM − HAND) shrinks by > 50% → KILLED.
- **K4 Order/time-in-session:** a drift-proxy classifier (per-file DC offset + 0.02-0.2 Hz power per channel, 64 features, one row per file, 5-fold GroupKFold over participants, LR).
  - If BA > 0.083 + 0.05 → order/drift structure flagged.
  - Then the best UBM arm is refit with the drift features regressed out (within training data). If Δ shrinks by > 50% → KILLED.
- **K5 Few participants:**
  - Drop-one-participant jackknife on Δ in each confirmation half. If any single drop takes the P1 point estimate below the margin, or if 2 or fewer participants supply > 50% of the summed positive Δ → STRONG becomes WEAK.
- **K6 Recording-level nuisance:**
  - Song from per-file statistics (per-channel median and IQR of 1-s log-variance, 64 features, one row per file, LR).
  - If BA > 0.083 + 0.05 → flagged. Then rerun the best UBM arm with per-file z-scoring; if Δ shrinks by > 50% while K6's own BA > 0.133 → KILLED.
- **Sensitivity checks (descriptive):** drop window k = 0 (the onset ERP); per-file z; the full 20-participant CV.

## 7. Second-dataset test (ds002721, exploratory)

- The 6 most-heard clips; 8-s windows at 0, 4, 8 and 12 s of each 20-s clip; each run processed as its own recording.
- Arms: HAND (pc8 on 19 ch), HANDz, UBM-base-mean, UBMz-base-mean, PERM-base-mean, with LR and GBM.
- 5-fold GroupKFold by participant; 100-rep shuffled-label null.
- Because of the contamination flag and small n, it is reported as "supports / doesn't support" and can't change the verdict.

## 8. Predicted numbers (my honest guesses before seeing labels)

- T1 balanced accuracy (chance 0.083):
  - HAND-best 0.13 (range 0.10-0.18), HAND-TRF 0.11
  - UBM-best 0.13 (0.10-0.18), PERM 0.12
  - Δ UBM − HAND ≈ 0.00 (−0.03 to +0.03)
  - Shuffled null mean 0.083
- T2 rank accuracy (chance 0.50), AST target: HANDz 0.53, UBM 0.53, PERM 0.52. The ONSET target is easier (0.55).
- K3 EMG arm: about chance to 0.11. K4/K6 recording-level classifiers: chance ± 0.03.
- Expected verdict: NULL (P(STRONG) ≈ 0.1, P(WEAK) ≈ 0.15).

## 9. Process rules

- A synthetic dry run of every analysis script runs before real fits.
- Embeddings are cached once, with atomic writes and a fresh process per participant.
- Any deviation goes in docs/deviations.md before I look at the affected result.
