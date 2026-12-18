# Pre-registered plans for three experiments

**Written 2026-12-09, before any model was run on these datasets.**

At the time of writing, I had downloaded the datasets and looked only at their *structure*: file formats, sampling rates, label vocabularies, label counts, and number of plants, babies and campaigns. The only model runs so far used random tensors or a synthetic sine/noise signal, to check shapes and speed. No embedding, probe or metric has been computed on real data. This file's SHA-256 hash is recorded in `docs/04_preregistration.sha256` and committed to a local git repo before the analysis code runs.

Any deviation found necessary later is logged in the results file under "Deviations", with the reason.

---

## Shared methods (all three experiments)

**Model.** Universal Brain Model, EEG input layer, released size **small** (21M encoder params, HF `facebook/universal-brain-small`, v0.1), frozen. Size **tiny** is run as a secondary robustness check and is not used for decisions.

**Preprocessing.** Each signal is wrapped as an `mne.io.RawArray` of type "eeg", with standard 10-20 electrode names and the `standard_1020` montage. It then goes through the **official** `universal_brain.load_processor(..., device="eeg")`. That gives exactly the pretraining pipeline: resample to 200 Hz, FIR band-pass 0.1–75 Hz, notch 50/60 Hz where valid, robust scaling per channel per recording, clip ±20, and MNI positions. No other cleaning.

**Embedding.** Mean over all output tokens (channels × 16 time patches): one vector per 8-s window.

**Controls.**
1. **PERM**: the same encoder with every parameter tensor's entries randomly permuted (seeds 0, 1, 2). This keeps the architecture, the input layer and each tensor's weight distribution, and destroys everything learned from human brains. The pretrained model is compared against the **best** of the three PERM seeds, which is conservative.
2. **HAND**: handcrafted features computed on the *same* preprocessed 200-Hz windows. Per channel: log relative band power in 0.5–4, 4–8, 8–13, 13–30 and 30–75 Hz (Welch); log variance; line length; skewness; kurtosis. These are averaged over channels, which gives 9 features.
3. **SHUF**: shuffled-label null. Labels are permuted within the training set (preserving group structure), the probe is refit and the test is scored. 200 repetitions give a null distribution and a permutation p-value.
4. **Held-out units.** CV always splits by the independent unit (plant, campaign or baby), never by window.

**Probe.** `StandardScaler` + `LogisticRegression` (L2, `class_weight="balanced"`). C is chosen by inner 5-fold CV over {1e-3, 1e-2, 1e-1, 1, 10, 100} on the training fold only. The same probe is used for UBM, PERM and HAND.

**Primary metric.** ROC AUC on held-out predictions (macro one-vs-rest AUC for multiclass).

**Pretrained vs PERM test.** A paired bootstrap of the AUC difference over held-out windows, resampling *groups* (cluster bootstrap), 2,000 resamples, one-sided p = share of resamples with difference ≤ 0.

**Multiple comparisons.** Holm–Bonferroni over the **7 primary confirmatory tests** listed below (P1–P7), α = 0.05 family-wise.

**Compute.** CPU only (4 cores). Expected GPU cost $0, against the $500 cap.

---

## Experiment 1: Does a human-brain model "understand" plants? (H11)

**Question.** Plants have electrical signalling but no brain. If UBM's pretraining on 113k hours of human brain activity learned general rules for how excitable tissue makes electrical signals, its frozen features should describe plant electrophysiology better than an identically built network with scrambled weights.

**Data.**
- **1a. PhytoNode ivy (Hedera helix)**, Zenodo 15095523, CC BY 4.0. Four plants (P1, P2, P3, P5), 2 differential channels, 1 Hz, outdoors July–Nov 2024, with on-site weather station data at 10-min resolution.
- **1b. Madariaga et al. 2024 plant response library**, figshare via Zenodo 20577639, CC BY 4.0. Single-channel recordings at 10 kHz from ~20 genera, with stimulus marker files.

**Signal mapping.**
- 1a: one plant sample becomes one "EEG" sample. Each 1-Hz recording is declared at 200 Hz, so an 8-s model window covers 1,600 s (26.7 min) of plant time, a 200× speed-up. CH1 → electrode C3, CH2 → C4. Windows are non-overlapping and tile each CSV file.
- 1b: real time. The processor resamples 10 kHz → 200 Hz. The single channel goes to Cz.

**Labels.**
- 1a. Weather is averaged over each window's real 26.7-min span.
  - **T1 light**: day (mean global radiation > 50 W/m²) vs night (< 1 W/m²). Windows in between are dropped.
  - **T2 rain**: rain (precipitation sum > 0 in the window) vs dry (zero precipitation in the window and ±2 h around it).
  - **T3 humidity**: top vs bottom tercile of relative humidity, terciles computed **within each calendar month**, which removes season.
  - **T4 temperature**: top vs bottom tercile of air temperature, within month.
- 1b. **T5 response**: for each stimulus marker (the first marker in each events file, and any later marker ≥ 16 s after the previous one), the 8 s before the marker are "pre" and the 8 s from the marker on are "post". A marker is used only if both windows fit in the file.

**CV.**
- 1a: leave-one-plant-out (4 folds). AUC is computed on pooled held-out predictions.
- 1b: GroupKFold (5 folds), where a group is the recording's directory (≈ one plant or session).

**Primary tests.** P1–P5: pretrained UBM-small AUC > PERM AUC, one per task T1–T5.

**Discovery.** All of the following must hold:
- (i) at least 3 of P1–P5 significant after Holm;
- (ii) on those tasks, pretrained AUC beats the SHUF null (p < 0.05);
- (iii) on those tasks, the direction holds in the majority of held-out plants (1a) or folds (1b).

It is a *strong* discovery if pretrained UBM also beats HAND on those tasks.

**Null.** Fewer than 3 of P1–P5 significant. If the pretrained model is significantly *worse* than PERM, that is reported as a "negative transfer" finding.

---

## Experiment 2: Does a human-brain model read volcanoes? (H16)

**Question.** Volcano-seismic events (long-period "LP" fluid resonance, volcano-tectonic "VT" rock fracture, and background noise "NTR") are classified by trained analysts. Do frozen human-brain features separate them, across recording campaigns, better than scrambled-weight features?

**Data.** Deception Island volcano (Antarctica) VSR databases, Zenodo 1307437, CC BY 4.0 (Cortes et al., SRL 2019).
- Campaign 1995 (`dec.95M.16c`): 133 files; LP 58, VT 41, NTR 189 segments.
- Campaign 2009 (`dec.09U.4c`): 269 files; LP 204, VT 36, NTR 467.
- Single vertical trace, int16, 50 Hz.

**Signal mapping.** Real time. 50 Hz → 200 Hz by the processor, single channel at Cz, robust scaling per file. Window: 8 s centred on each labelled segment's midpoint. Where the file is shorter than the window, the trace is zero-padded symmetrically to 8 s before preprocessing.

**Task.** 3-class LP / VT / NTR.

**CV.** Train on 2009 and test on 1995, then train on 1995 and test on 2009. This is a held-out campaign: different years, and possibly different instrument and station configuration.

**Primary metric.** Macro OvR AUC, averaged over the two directions. Balanced accuracy is secondary.

**Primary test.** P6: pretrained > PERM (cluster bootstrap over files, pooling both directions' test sets).

**Discovery.**
- P6 is significant after Holm, **and** pretrained beats SHUF (p < 0.05) in both directions.
- *Strong*: it also beats HAND.

**Null.** P6 is not significant.

**Exploratory only (not confirmatory):** a 4× time-compressed mapping (50-Hz data declared at 200 Hz).

---

## Experiment 3: Is a volcano having a "seizure"? (H17)

**Question.** Epilepsy researchers have long called seizures "quakes of the brain", on statistical grounds. Turn that around. Train a seizure detector on human EEG through UBM, then show it volcano seismograms it has never been trained on. Does its "seizure probability" go up for real volcanic events compared with background noise, *beyond* what any generic detector of "something happening" would show?

**Data (probe training).** Helsinki neonatal EEG seizure dataset (Stevenson et al. 2019), Zenodo 4940267, CC BY 4.0, de-identified, ethics approval included. It is not in UBM's released EEG pretraining list. We use the 18 babies with the most consensus seizure time: 41, 5, 38, 69, 39, 19, 14, 78, 66, 67, 13, 75, 9, 4, 50, 73, 1, 20. 256 Hz, 10-20 referential channels.

**Labels.** Non-overlapping 8-s windows. **Seizure** = all three experts mark seizure for all 8 s. **Non-seizure** = all three experts mark non-seizure for all 8 s and ±30 s around them. Each baby is capped at 150 windows per class (random, seed 0).

**Single-channel probe.** Each EEG channel of each window is embedded *alone*, as a 1-channel recording at its own 10-20 position. The probe is trained on these single-channel embeddings. At test time, the window's seizure score is the mean probability over its channels. This makes the probe usable on single-trace seismograms.

**Split.**
- Babies are split 12 train / 6 held-out, with seeded assignment and stratification by seizure time.
- **Sanity check S1** (not in the Holm family): held-out-baby window AUC ≥ 0.60. If S1 fails, Exp 3 is declared **uninterpretable**, not null.

**Zero-shot application.** Each volcano window from Exp 2 (both campaigns, all segments) is placed at each of the 19 standard 10-20 positions used in training. Its "seizure score" is the mean probability over positions.

**Primary test P7.** AUC of the seizure score for events (LP ∪ VT) vs NTR is higher for the pretrained-UBM probe than for the PERM-encoder probe, which is trained identically on the same human data (cluster bootstrap over files).

**Also required for discovery.**
- The pretrained-UBM zero-shot AUC is > 0.5 under a permutation test of volcano labels (p < 0.05).
- It exceeds the HAND-feature seizure probe's zero-shot AUC.

**Discovery.** P7 is significant after Holm, **and** both conditions above hold.

**Null.** Any of these fails. Note that AUC > 0.5 alone is **not** a discovery, because any "energy" detector would flag events over noise.

**Secondary, directional (not confirmatory).** LP (sustained, resonant, rhythmic) gets a higher seizure score than VT (brief fracture), because seizures are sustained rhythmic discharges.

---

## What gets reported regardless of outcome
All of the following, with nulls stated as plainly as hits:
- every AUC
- every CI
- every p (raw and Holm)
- per-plant, per-direction and per-baby results
- the tiny-model robustness run
