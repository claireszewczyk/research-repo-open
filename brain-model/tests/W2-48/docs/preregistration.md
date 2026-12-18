# Pre-registration: W2 #48, heartbeat-locked UBM embeddings and meditation depth

Version 1.0, 16 Dec 2026, written before any primary-data outcome was computed. Its SHA-256 goes into `docs/00_hashes.txt` before the primary data is downloaded in bulk. Before writing this, I opened only one ds008836 header, channel list and events file (sub-001 ses-1) and one ds001787 BDF (sub-001 ses-01), to confirm that the channels and ratings exist. On that BDF I ran a channel-quality check on 60 s of EXG data (kurtosis and autocorrelation, no labels). Nothing else was computed.

## 0. Datasets (checked reachable before hashing)

- **Primary: OpenNeuro ds008836** (CC0, 39 experienced Vipassana meditators × 2 sessions). It has 64 EEG channels at 500 Hz, plus ECG, EMG1-4 (sternocleidomastoid), RESP and GSR. Depth ratings run 1-5 ("deepest level since last report"), given spontaneously (emerge) or prompted (probe), inside two 35-min eyes-closed meditation blocks per session: SILENT, and SAPO with a tone every 1 s. Confirmed: an `ECG` channel and `depth_rating` rows with a `depth` column. **No swap needed.**
- **Second: OpenNeuro ds001787** (CC0, 24 meditators, a different lab: Delorme/Brandmeyer). It is BioSemi 64-channel EEG at 256 Hz, plus EXG1-8, Resp, GSR and Plet. Every ~2-2.5 min a voice prompt (event 128) asks for depth (0-3), then mind wandering, then tiredness. The keys come from `code/MW_Current_TextFileBIDS.zip` (`subNN[_2]_info.txt`): the key pressed at status 1 is the depth rating. Log times are aligned to EEG by matching the k-th "question asked" line to the k-th event-128 onset (median offset). The ECG is not labelled. In sub-001 ses-01, EXG5 is ECG-like (kurtosis 22, period about 0.95 s) and the others are noise. **No swap needed**, with a per-recording ECG gate (§2.3).
- Budget: about 270 MB per ds008836 session, fetched with HTTP Range requests for the rating segments only (the EEGLAB .fdt is sample-major float32). If range fetching fails, whole files are downloaded one at a time and deleted after use. All 39 × 2 sessions are processed in order sub-001..039. If processing isn't finished 3 h after the hash, the analysis runs on the subjects completed so far and this is logged as a deviation.

## 1. Hypotheses

Within person, windows from rating segments the meditator rates as **deep** differ in heartbeat-locked UBM embeddings from **shallow** ones:

- **P1 (UBM decodes depth):** R-locked UBM features decode deep vs shallow above chance in held-out people.
- **P2 (UBM beats HAND):** R-locked UBM alone has a higher within-person AUC than HAND alone.
- **P2b (UBM adds to HAND, the core claim):** UBM+HAND has a higher AUC than HAND alone.
- **P3 (the heartbeat matters):** R-locked UBM has a higher AUC than randomly timed UBM windows from the same segments.
- **P4 (pretraining matters):** R-locked UBM has a higher AUC than R-locked PERM (scrambled weights).
- **S1-S4 (second dataset):** P1, P2b, P3 and P4 repeated on ds001787 with identical code.

## 2. Data handling

### 2.1 Rating segments (ds008836)
- Use only ratings inside `silent_emerge`, `silent_probe`, `sapo_emerge` and `sapo_probe`. Ratings of 0 are dropped and values above 5 are set to 5 (as in the source article).
- Anchor t0 = onset of the matching `report_window_begin` (emerge) or `prompt_window_begin` (probe): the last such event before the `depth_rating` row and within 15 s of it.
- Segment = [max(t0 − 60 s, previous `confidence_rating` onset + 3 s, block begin), t0 − 5 s]. Segments shorter than 20 s are dropped, as are segments that contain a `boundary` event or NaNs.

### 2.2 Rating segments (ds001787)
- Segment = [max(tq − 62 s, previous question's last key press + 5 s, 0), tq − 2 s], where tq = event-128 onset. Segments shorter than 20 s are dropped.
- Depth = the key at status 1 (0-3). Only numeric keys count.
- A session's log is matched to an EEG file by subject number and session (`subNN_info` = ses-01, `subNN_2_info` = ses-02). If fewer than 70% of questions align within ±3 s after the offset is applied, that session is excluded.

### 2.3 Signals
- EEG is re-referenced to the common average of all 64 scalp channels in each segment.
- UBM input channels (8): F3, Fz, F4, C3, Cz, C4, Pz, Oz. For ds001787, BioSemi A1-B32 are mapped to 10-20 names with MNE's `biosemi64` montage order.
- ECG: the `ECG` channel in ds008836. In ds001787, the EXG1-8 channel with the highest kurtosis after a 5-30 Hz band-pass, and only if kurtosis > 8 and the detected HR is 40-120 bpm with an RR CV < 0.25. Otherwise the recording is excluded.
- R-peaks come from `neurokit2.ecg_peaks` (default method) on the segment's ECG. Segments with physiologically implausible RR (< 0.33 s or > 1.8 s in more than 10% of beats) are dropped.

### 2.4 Windows
- **R-locked:** [R − 0.5 s, R + 1.5 s] (2 s). Up to 20 per segment, evenly spaced over the segment's beats, fully inside the segment.
- **Random:** the same number per segment, onsets uniform at random (seed = hash of subject/segment) inside the segment.
- **ECG-regressed R-locked (K2):** the same R windows after regressing ECG and its lags (−20 to +20 ms in 4 ms steps) and its first derivative out of each EEG channel by least squares over the segment.
- Embedding: `universal_brain` "small" EEG encoder and processor (`load_processor(...)(raw, starts, duration=2.0)`), frozen. Tokens (W, 8 ch × 4 time slots, 384) are averaged over channels within each 0.5 s time slot, giving 4 × 384 = 1536 features per window ("time-resolved"). PERM is round 1's `permuted(enc, seed=0)`: every parameter tensor's entries are randomly permuted.

### 2.5 HAND (the strongest honest expert feature set, computed per window, with segment-level values attached to each window)
- **Cardiac:** segment mean HR, SDNN, RMSSD, LF/HF (Lomb-Scargle on RR, 0.04-0.15 / 0.15-0.4 Hz), and the window's own preceding and following RR intervals.
- **HEP:** mean amplitude 200-600 ms after R at each of the 8 channels, both per window (single beat) and as the segment-average HEP. Random windows get the same measure at the same latencies relative to their own time 0.5 s, so the feature definitions match.
- **Spectral (segment Welch, 4 s):** log absolute delta, theta, alpha, beta, low-gamma (30-45 Hz) and relative theta and alpha, averaged over frontal (F3/Fz/F4), central (C3/Cz/C4) and posterior (Pz/Oz) groups; theta/alpha ratio; individual alpha peak frequency (7-14 Hz, posterior). Plus window log band powers (theta, alpha, beta, 30-45 Hz), averaged over the 8 channels.
- **Movement/EMG:** log RMS of EMG1-4 (20-200 Hz) for the segment and the window (ds008836 only); scalp 30-45 Hz log power at T7/T8 (segment and window).
- **Eyes and drowsiness:** frontal (Fp1/Fp2) 0.5-2 Hz log power (segment and window); time in block (s).
- **Respiration:** rate (dominant frequency 0.1-0.7 Hz) and log amplitude.
- **Arousal:** GSR mean and slope over the segment.
- Block type (SAPO = 1) is **not** a feature, because labels are already balanced within block type.

### 2.6 Labels
Within each person × block type (SAPO / SILENT; ds001787 has one block type), deep = rating > that cell's median and shallow = rating < that median; ties at the median are dropped. A person enters the analysis only with at least 4 deep and 4 shallow segments overall.

## 3. Analysis

- **Normalisation:** each feature is z-scored within person × session, using all of that session's windows, label-free.
- **Probe:** StandardScaler → PCA(min(100, d), fitted on training folds) → LogisticRegression(C=0.05, class_weight="balanced", max_iter=2000). No hyperparameter search. The same probe is used for every feature set.
- **Cross-validation:** GroupKFold(5) over people (person-wise holdout); every window of a held-out person is scored. For UBM+HAND, the two blocks are concatenated after z-scoring.
- **Metric:** within-person AUC (window-level, deep = positive) for each held-out person, averaged over people. Secondary: segment-level AUC (mean window score per segment) and pooled AUC.
- **Tests:**
  - P1: a segment-level label-shuffle null. Segment labels are permuted within person × block type, the full CV is rerun, 200 reps. One-sided p = (1 + #null ≥ obs) / 201. The same null is reported for HAND and UBM+HAND (200 reps each) and PERM.
  - P2, P2b, P3, P4: paired differences of per-person AUC. Person-cluster bootstrap with 5000 reps; one-sided p = fraction of bootstrap mean differences ≤ 0. A Wilcoxon signed-rank test is reported too.
  - **Holm correction** across the primary family {P1, P2, P2b, P3, P4}, and separately across the second-dataset family {S1, S2b, S3, S4}.

## 4. Thresholds and verdict rules

- P1 passes if Holm p < 0.05 **and** mean within-person AUC ≥ 0.55.
- P2, P2b, P3 and P4 pass if Holm p < 0.05 **and** the mean difference is ≥ 0.02 AUC.
- **STRONG:** P1, P2b and P3 pass in the primary dataset; S1 and S2b pass in ds001787; and K2 keeps at least 50% of the P2b gain.
- **WEAK:** P1 and P2b pass in the primary dataset but P3, the replication or K2 fails; or P1 passes and P2b misses narrowly (p < 0.05 uncorrected).
- **NULL:** P1 fails, or UBM+HAND adds nothing over HAND (P2b fails at p ≥ 0.05 uncorrected).
- **KILLED:** P1 and P2b pass, but a kill test explains them: K2 removes more than 50% of the gain, PERM ≥ UBM, or random timing ≥ R-locked with the claim resting on locking.
- **BLOCKED:** the data can't be processed.

## 5. Kill tests

- **K1 random timing:** P3.
- **K2 ECG regression:** P1 and P2b rerun on ECG-regressed R-locked UBM.
- **K3 PERM:** P4, plus PERM shown next to every UBM number.
- **K4 block type:** P1, P2 and P2b within SAPO only and SILENT only (descriptive).
- **K5 heart-rate-only control:** AUC of HR+HRV features alone, and of HEP alone, to show what each part of HAND carries.
- **K6 confidence:** P1 and P2b restricted to ratings with confidence ≥ 3 (descriptive).
- **K7 segment-level:** all primary comparisons at the segment level (descriptive).

## 6. Predicted numbers (my honest guess)

| Quantity | Prediction |
|---|---|
| HAND within-person AUC | 0.60 |
| UBM R-locked | 0.57 |
| UBM random | 0.57 |
| PERM R-locked | 0.55 |
| UBM+HAND − HAND | +0.005 (n.s.) |
| R-locked − random | 0.00 (n.s.) |
| ds001787 | all closer to 0.5 (fewer ratings, 0-3 scale) |
| Expected verdict | **NULL** (UBM doesn't add to HAND, and heartbeat locking adds nothing) |

## 7. Ethics and scope

Public, consented, de-identified CC0 data only. Ratings are used as labels and nothing else. There are no diagnosis claims, and no attempt is made to identify anyone or to read thoughts. UBM weights are CC BY-NC 4.0, so this is non-commercial research only. CPU only.
