# Pre-registration: idea #17, finger-pulse PPG read as EEG, does frozen UBM predict breathing rate?

**Written 2026-12-16 (UTC), before any primary or second-dataset signal was downloaded or analysed.** Its SHA-256 is in `docs/preregistration.sha256`, computed the same way as round 1's `docs/04_preregistration.md` (`sha256sum docs/preregistration.md`).

What I had looked at when writing this: README, dataset_description, participants and sidecar JSON files; S3 key listings with sizes; and the first lines of one physio file per dataset (AOMIC sub-0001 and ds003592 sub-01) to confirm the column layout. No model, feature or reference breathing rate has been computed on real data. Model runs so far used only a synthetic sine wave, to check shapes (one channel → 384-dim embedding).

Round 2's own pick (#38, mouse sleep) and its kill tests (#139, #82, #147, #83, #104, #96, #101) are out of scope and untouched.

---

## 0. Dataset swap (logged before any primary download)

The round 2 notes gave **ds003838** (primary) and **ds006848** (second). Their S3 listings and sidecars show:
- **ds003838**: the `ecg/` folder has two channels, `PPG` (MISC) and `ECG`. There is **no respiration belt, airflow or capnography channel**.
- **ds006848**: 63 EEG channels plus `PPG` and `ECG`. Again **no breathing reference**.
- Both come from the **same lab and rig** (Ural Federal University, Brain Products actiCHamp), so they would not be an independent second dataset either.

A breathing rate derived from the ECG would share respiratory sinus arrhythmia with the PPG. That makes it circular for this question, so I won't use it. Following the instruction to "swap in the closest public alternative", I'm using these instead:

| Role | Dataset | Host | PPG | Breathing reference | People | Licence |
|---|---|---|---|---|---|---|
| **D1, primary** | **AOMIC-PIOP1, ds002785**, `task-restingstate_acq-mb3_recording-respcardiac_physio` | OpenNeuro S3 | finger pulse oximeter (Philips PPU), 496 Hz (read from each sidecar) | pneumatic respiration belt, same file | 198 files listed | CC0 |
| **D2, second** | **ds003592** (Spreng neurocognitive ageing), `ses-1_task-rest_physio` | OpenNeuro S3 | scanner pulse ox, 40 Hz (read from each sidecar) | respiration belt, same file | 231 files listed | CC0 |

D2 differs from D1 in lab, country (USA and Canada vs the Netherlands), scanner vendor and sites (2 sites, Ithaca and Toronto), PPG sampling rate, and age (younger and older adults). Both are resting-state recordings of about 10 minutes, with free breathing. A Hugging Face mirror of PhysioNet's BIDMC set exists, but I am **not** using it, because physionet.org is blocked here and using its mirror would be a workaround. The by-hand list says this.

## 1. Hypotheses

- **H1 (main).** A ridge probe on frozen UBM-small embeddings of finger PPG fed in as one EEG channel predicts the belt-measured breathing rate in held-out people more accurately than (a) the same pipeline with scrambled weights (PERM) and (b) a deliberately strong handcrafted PPG-respiration feature set (HAND).
- **H2 (transfer).** The probe trained on D1 keeps that advantage on D2 with no retuning.
- **H3 (it's breathing).** UBM's skill tracks breathing *within* a person, collapses when the breathing rhythm is destroyed but beat morphology kept (K2), and is not explained by heart rate (K1).

## 2. Signals, segments and the reference

**Common rate.** For each recording, the sampling rate is read from its sidecar. PPG and belt are both resampled to **40 Hz** (`scipy.signal.resample_poly`), the lowest rate across the two datasets. This happens before anything else, for all methods.

**Polarity rule.** PPG is band-passed 0.5-8 Hz. If the skewness of the whole filtered recording is negative, the PPG is multiplied by -1. Same rule for all methods and datasets.

**Segments.** 32-s segments with a 16-s step, covering the recording.

**Reference breathing rate (per segment).** The belt (40 Hz) is band-passed 0.1-0.75 Hz (Butterworth order 2, zero-phase, whole recording), then:
- count RR: peaks from `find_peaks(distance=1.5 s, prominence=0.5×SD of the segment)`. RR = 60·(n-1)/(t_last - t_first), needing n ≥ 3.
- spectral RR: Welch peak in 0.1-0.75 Hz (zero-padded to 0.01 Hz resolution).
- A segment is **kept** if n ≥ 3, the CV of breath intervals is ≤ 0.5, |count - spectral| ≤ 3 bpm and RR is in 4-45 bpm. **Reference = count RR.**

**PPG quality.** Beats are detected on the 0.5-8 Hz PPG with `find_peaks(distance=0.33 s, prominence=0.3×SD)`. A segment is dropped if PPG SD = 0, there are fewer than 10 beats, median HR is outside 35-150 bpm, or more than 20% of beat intervals deviate more than 30% from the segment median. **The same kept segments are used for every method.** Recordings with fewer than 5 kept segments are dropped.

## 3. Representations

**UBM, primary mapping X4 ("4x compression").** The whole 40-Hz PPG recording becomes a one-channel `RawArray` (channel name `Cz`, standard_1020 montage) declared at **160 Hz**. 32 s of real time therefore fills one 8-s model window, and heart rate (about 1-1.5 Hz) sits at about 4-6 Hz while breathing (0.1-0.5 Hz) sits at 0.4-2 Hz. Preprocessing is the official `load_processor("small", device="eeg")` (resample to 200 Hz, 0.1-75 Hz band-pass, notch, robust scaling, clip ±20). The embedding is the mean over all output tokens: 384 dimensions per segment. The encoder is frozen.

**UBM, secondary mapping X1 ("real time", kill test K4).** Declared at the true 40 Hz. Each 32-s segment is four consecutive 8-s windows, and their four embeddings are concatenated (1,536 dimensions).

**PERM.** Same encoder, every parameter tensor's entries permuted (round 1's `permuted()`), seeds 0, 1 and 2, same mapping. The **best** PERM seed (lowest D1 CV MAE) is compared, which is conservative.

**HAND (strong on purpose).** About 118 features per segment, computed from the 40-Hz PPG segment in real time:
- The three classic respiratory modulations of the PPG (Charlton et al. 2016; Karlen et al. 2013), taken from detected beats:
  - **RIIV**: beat baseline intensity (trough values)
  - **RIAV**: pulse amplitude, peak minus preceding trough
  - **RIFV**: beat-to-beat intervals
- Each series is interpolated (cubic) to 4 Hz and linearly detrended. From each one, HAND takes: the Welch spectral-peak RR in 0.1-0.75 Hz; the normalised PSD in 24 bins of 0.025 Hz covering 0.1-0.7 Hz; and a count-based RR (peaks of the 0.1-0.75 Hz band-passed series, the same rule as the reference).
- **Smart fusion** (Karlen 2013): the mean of the three spectral RRs and their SD.
- The raw PPG's normalised PSD in the same 24 low-frequency bins.
- HR, SDNN, RMSSD, mean pulse amplitude (log) and pulse amplitude CV.
- Round 1's generic 9 HAND features on the UBM-preprocessed window.

**FUSION-0** (no training, reported only): the smart-fusion RR used directly as the prediction.

**HRTWIN** (kill test K1): HR, SDNN, RMSSD and log mean pulse amplitude only.

**MEAN**: predicts the training-set mean (reference floor).

## 4. Probe and evaluation

- **Probe** (identical for every representation): `StandardScaler` + `Ridge`, with alpha in logspace(-2, 5, 8) chosen by inner GroupKFold(5) over subjects on the training data, scored by MAE. Predictions are clipped to 4-45 bpm.
- **D1:** outer **GroupKFold(10) by subject**, with subject-to-fold assignment fixed by seed 0. A subject is never in train and test at once.
- **D2 transfer:** probes (and PERM seed choice) are fit on **all of D1** and applied to D2 frozen. No retuning, no recalibration, no mean shift.
- **D2 within-dataset** (secondary, to separate "no info" from "no transfer"): GroupKFold(10) by subject within D2.
- **Metrics:**
  - MAE (bpm) over pooled held-out segments (primary)
  - **within-subject r**: per subject with ≥ 5 segments and reference SD ≥ 0.5 bpm, the Pearson r between prediction and reference, averaged after Fisher z, then back-transformed
  - pooled Pearson r
- **Comparisons:** subject-cluster bootstrap, 2,000 resamples, one-sided p = share of resamples with difference ≤ 0 in the favourable direction.
- **Shuffled-label null:** 200 repetitions. Each one permutes y among training segments within every outer fold, refits UBM's probe in full (inner CV included) and scores the true test labels. p = (1 + #null MAE ≤ observed) / 201.

## 5. Primary confirmatory tests (Holm-Bonferroni over these 6, α = 0.05)

| Test | Comparison | Passes if |
|---|---|---|
| **P1** | D1: MAE(UBM) < MAE(PERM-best) | Holm p < .05 |
| **P2** | D1: MAE(UBM) < MAE(HAND) | Holm p < .05 |
| **P3** | D2 transfer: MAE(UBM) < MAE(HAND) | Holm p < .05 |
| **P4** | D1: within-subject r(UBM) > within-subject r(HAND) | Holm p < .05 |
| **P5** | D1: UBM MAE beats the shuffled-label null | Holm p < .05 |
| **P6** | D2 transfer: MAE(UBM) < MAE(PERM-best) | Holm p < .05 |

## 6. Kill tests

| Test | What it does | Kill / flag rule |
|---|---|---|
| **K1** HR twin | HRTWIN probe on D1 | **Flag** "UBM reads heart rate" if HRTWIN MAE ≤ UBM MAE + 0.2 bpm, *or* UBM within-subject r < 0.10 |
| **K2** Beat shuffle (rhythm destroyed, morphology kept) | Each recording is cut into beats (trough to trough), beat order is shuffled within consecutive 16-s blocks (seed 0) and the signal re-concatenated. The *frozen* D1-trained probes are applied to the surrogate's segments, each subject scored by the outer-fold probe that held that subject out, with the reference taken from the real belt | **Kill** H3 for a method if its surrogate within-subject r ≥ 50% of its real within-subject r (and real r ≥ 0.10). Prediction: everyone collapses |
| **K3** Morphology destroyed, timing kept (bonus) | Each beat is replaced by one fixed template (a Hann pulse 0.25 s wide, unit height, flat baseline) centred on the detected systolic peak. RIIV and RIAV are gone and only beat timing (RIFV and RSA) remains. UBM, PERM-best seed and HAND are **retrained** on the surrogate with the same D1 CV | Reports how much UBM keeps. "UBM is reading beat timing" if K3 within-subject r ≥ 70% of real. **UBM "still works"** if K3 UBM MAE < K3 PERM MAE (bootstrap p < .05) |
| **K4** Timescale | The X1 real-time mapping, through the same D1 CV, for UBM and PERM-best seed | If the X1 and X4 conclusions on P1/P2 differ, both are reported. **The primary stays X4** |
| **K5** Reference quality | P1, P2 and P4 re-computed on the strict subset (count and spectral within 1.5 bpm) | **Flag** if the sign of any UBM-minus-control difference flips |
| **K6** Per site | D2 transfer MAE and within-subject r by site (Ithaca, Toronto) | Reported. **Flag** if UBM's P3 advantage comes from one site only |

## 7. Verdict rules (fixed now)

- **STRONG**: P1, P2, P3 and P5 pass after Holm, and K2 does not kill UBM.
- **WEAK**: P1 and P5 pass (UBM carries breathing information beyond chance and beyond scrambled weights), but P2 or P3 fails (HAND is as good or better), or K2 kills UBM.
- **NULL**: P1 or P5 fails.
- **BLOCKED**: fewer than 50 usable D1 subjects or 50 usable D2 subjects.

## 8. Predicted numbers (made before any data)

| | MAE D1 (bpm) | within-subject r D1 | MAE D2 transfer |
|---|---|---|---|
| MEAN | 2.8 | n/a | 3.2 |
| HAND | 1.6 | 0.55 | 2.2 |
| FUSION-0 | 2.0 | 0.50 | 2.3 |
| UBM (X4) | 2.2 | 0.30 | 3.0 |
| PERM-best | 2.5 | 0.15 | 3.3 |
| HRTWIN | 2.7 | 0.05 | 3.2 |

- **K2**: within-subject r drops to about 0.05 for every method.
- **K3**: UBM keeps about 60% of its within-subject r, so it's partly reading beat timing.
- **Predicted verdict: WEAK.** UBM beats PERM and the null, and HAND beats UBM.

## 9. Compute and rules

CPU only, 4 cores, $0 GPU spend. One fresh Python process per subject for embedding, files written atomically, embeddings cached once. Encoder only, CC BY-NC weights, non-commercial. Public CC0, de-identified data only. Breathing rate is a physiological measurement, and none of this is a diagnosis claim. Nothing gets emailed, submitted or posted. Before real data, the synthetic dry run in `code/synth.py` must show HAND recovering the planted rates (MAE < 1.5 bpm). Any deviation is logged in `docs/deviations.md` before results are looked at.
