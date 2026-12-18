# R3-80 pre-registration: does one TMS pulse make an awake brain read as N2?

Written 2026-12-16 ~03:35 UTC, before any EEG data file (ds002094, ds008037, ds005555, ds006695) was downloaded.
Only metadata was read first: dataset_description, participants.tsv/json, README, one subject's
`*_eeg.json`, `*_events.tsv`, `*_channels.tsv` (ds002094 sub-728; ds008037 sub-001; ds005555 sub-1).
Hashed with SHA-256 into docs/00_hashes.txt and committed before the first data download.

## 0. What the metadata showed (fixed facts this plan is built on)

- **ds008037 "control" condition = TMS over the shoulder.** participants.json: `Shoulder_TMS_Intensity` = "Stimulator output
  during stimulation of the shoulder control site"; events label `Control`; ratings for click sound, discomfort, pain and
  muscle twitch are collected for the shoulder exactly as for the three cortical sites. So control delivers the coil click,
  coil vibration and a somatic sensation, but no cortical stimulation. Intensity is somewhat lower than the cortical sites
  (sub-001: 54 vs 62 %MSO). A `WhiteNoise` column exists (noise masking was used, level per person). It is a sham-like
  control for click + sensation, not an inert sham.
- ds008037 is 1 kHz, 62 channels, FPz reference, ~120 pulses per run, **inter-pulse interval 2.5-3.5 s** (sub-001 control:
  median 2.91 s, max 3.50 s). The 4.1-s rule of the brief cannot be met in this set (see section 5).
- ds008037 run files are ~90 MB (.fdt), not 659 MB; 40 people x (control + one active + rest) is about 12 GB.
- ds002094: 5 kHz, 30 channels, POz reference, `R128` = pulse, pulse site/intensity not in events.
- ds005555 (BOAS) acq-psg: 256 Hz EDF, EEG channels PSG_F3, PSG_F4, PSG_C3, PSG_C4, PSG_O1, PSG_O2 (no Fz/Cz/Pz),
  30-s epochs with `stage_hum` (human) and `stage_ai`.

## 1. Montage, reference, preprocessing (identical for every dataset)

- **Channels: F3, F4, C3, C4, O1** = the brief's list (Fz, Cz, Pz, F3, F4, C3, C4, O1 "where present") intersected with
  the channels present in the human-sleep training set. Fz/Cz/Pz are absent from BOAS PSG, so they are not used.
- **Reference.** BOAS PSG used as stored. TMS sets (ds002094, ds008037) re-referenced to linked mastoid-like electrodes
  (TP9+TP10)/2 to approximate PSG mastoid referencing. If TP9 or TP10 is missing/flat for a person, the remaining one is used.
- **TMS artefact.** In the native-rate data, samples from -5 ms to +30 ms around every pulse are replaced by linear
  interpolation (per channel) before any filtering or resampling, so ringing cannot leak into windows.
- Resample to 500 Hz (MNE `resample`, applied to a segment with >= 1 s padding either side of each window, then cut).
- Each 2-s window: per-channel mean removed and linear detrend. Units: volts. Then the universal-brain processor
  (`load_processor("small", device="eeg")`, defaults: resample to 200 Hz, notch, low-pass) and the frozen
  `load_encoder("small", device="eeg")`. Feature = mean of the output tokens over all tokens -> 384-d vector.
- **Flat-channel screen**: a montage channel with robust SD < 0.1 uV over a run excludes that run.

## 2. Windows and pulse gates

- Window length 2.000 s (1,000 samples at 500 Hz).
- **post** = pulse +30 ms to +2,030 ms. **pre** = pulse -2,030 ms to -30 ms. **post300** = +300 ms to +2,300 ms (K3).
- **IPI gate (ds002094):** keep a pulse only if both the previous and next inter-pulse intervals are >= 4.1 s
  (first pulse: >= 2.1 s from recording start; last pulse: >= 2.4 s before recording end).
- **Muscle gate:** per pulse, mean over montage channels of 30-100 Hz band power (Welch on native-rate data, after the
  interpolation step, band-pass 30-100 Hz FIR, mean squared amplitude) in +30..+80 ms. Drop pulses above that person's
  95th percentile (computed per person over all pulses of the dataset being analysed, after the IPI gate).
- **Amplitude/rail gate:** drop a window if any montage channel peak-to-peak > 500 uV after preprocessing
  (applied identically to pre, post, rest and sleep windows).
- A person needs >= 20 surviving pulses (ds002094) or >= 20 per condition (ds008037), else excluded.

## 3. Human sleep probe (S1)

- **Training people:** ds005555, the first 50 participants in numeric order whose acq-psg EDF has all 5 montage channels and
  `stage_hum` in {0,1,2,3,4}. People 1-40 of that list = TRAIN, 41-50 = GATE (held out).
  Stage codes are read from the events JSON; mapping to W/N1/N2/N3/REM fixed from it (unscored/artefact epochs dropped).
- Windows: each 30-s epoch split into 15 non-overlapping 2-s windows, each labelled with its epoch's human stage.
  Per person, at most 120 windows per stage, randomly drawn (seed 0).
- **Probe:** StandardScaler + multinomial LogisticRegression (C = 1.0, class_weight = "balanced", max_iter 2000),
  5 classes. The same probe recipe, on the same windows, is trained for each feature set (UBM, PERM, HAND).
- **Score:** S = P(N2) + P(N3).
- **K5 gate:** on GATE people, AUC of P(N2) for N2 vs W windows (UBM features) must be >= 0.80, else STOP (no TMS result
  is interpreted). Reported also for PERM and HAND and for S.
- **Robustness (ds006695, only if time allows):** apply the trained probe to forehead/PSG data of ds006695 and report AUC;
  descriptive only, does not gate.

## 4. Feature sets (controls)

- **UBM**: frozen small/eeg encoder as above.
- **PERM**: the same architecture with every weight tensor's entries randomly permuted (torch generator seed 7), same
  processor and pooling.
- **HAND** (per channel, 5 ch x 9 = 45 features): log10 band power delta 0.5-4, theta 4-8, alpha 8-12, sigma 12-16,
  beta 16-30, gamma 30-45 Hz (Welch, 1-s segments); aperiodic 1/f slope (linear fit of log power vs log freq, 2-40 Hz);
  log line length; log peak-to-peak amplitude (the evoked-amplitude feature).

## 5. Tests

### Primary set: ds002094 (all 20 people, runs tmseeg1 and tmseeg2 pooled)

- Per person: D = mean S(post) - mean S(pre) over surviving pulses, for each feature set.
- **P1a:** D_UBM > 0 across people, Wilcoxon signed-rank, one-sided, p < 0.01.
- **P1b:** D_UBM - D_HAND > 0 and D_UBM - D_PERM > 0, each by a paired bootstrap over people (10,000 resamples, seed 1),
  95% percentile CI excluding 0.
- **Shuffled null:** within each person, randomly swap post/pre labels per pulse (sign flip), recompute the group mean of D;
  10,000 reps (seed 2); report permutation p for UBM, HAND, PERM.

### Second set: ds008037 (first 40 people in participants.tsv order with control, premotor and rest EEG files)

- Active site fixed in advance: **premotor** (fronto-central target, nearest to the K-complex's frontal maximum, less
  frontal-muscle artefact than prefrontal). Prefrontal/parietal are not downloaded.
- **Baseline change (forced by the 2.5-3.5 s IPI):** an in-run 2-s pre window would contain the previous pulse's
  +0.5..+2.5 s response, so the primary baseline is **resting EEG of the same person** (task-rest, eyes open, 2-s
  non-overlapping windows, same preprocessing, minus the TMS-artefact step). post windows (+30..+2,030 ms) never reach the
  next pulse (min IPI 2.52 s; pulses with next IPI < 2.1 s dropped). No previous-IPI gate is possible here.
  D2 = mean S(post) - mean S(rest).
- The in-run pre window (-2,030..-30 ms) is still computed and reported as a secondary, known-contaminated baseline.
- **P2:** D2_UBM(premotor) > 0, Wilcoxon one-sided p < 0.01, and P1b's two bootstrap comparisons (vs HAND, PERM) on D2.
- **P3 (kill condition #99):** per person, A = mean S(post, premotor) - mean S(post, control) > 0 (the rest baseline cancels).
  Wilcoxon one-sided p < 0.01; null: permute premotor/control labels among that person's pulses, 10,000 reps (seed 3).

### Boring-twin tests

- **Twin 1, amplitude-matched (K4):** per person, rest windows (task-rest) and post windows each get delta power
  (mean over montage channels of log10 0.5-4 Hz power). Each post window is greedily matched without replacement to the
  rest window of the same person with the closest delta power, accepted only if |diff| <= 0.05 log10 units.
  M = mean S_UBM(matched post) - mean S_UBM(matched rest). Test: M > 0 across people, Wilcoxon one-sided p < 0.01
  (ds002094; also reported for ds008037 premotor). People with < 10 matched pairs are excluded from this test.
- **Twin 2, click/sensation (K2):** ds008037 control vs premotor (P3).
- **Twin 3, muscle:** the 0-30 ms exclusion/interpolation and the 30-80 ms muscle gate. Also reported: D_UBM with the
  gate at the 80th percentile.
- **Twin 4, expectation/rhythm:** pre windows come from the same run; D_UBM reported by previous-IPI tercile; a
  Spearman correlation of per-pulse post-pre with previous IPI is reported.
- **Twin 5, evoked shape (K3):** D300 = mean S(post300) - mean S(pre).

## 6. Kill tests and verdict rule (applied mechanically)

- K1: median over people of D_HAND >= median of D_UBM -> at most WEAK.
- K2: in ds008037, median of D2_UBM(control) >= median of D2_UBM(premotor) (equivalently P3's median A <= 0) -> KILLED (click/sensation).
- K3: D300_UBM not > 0 at Wilcoxon one-sided p < 0.01 -> evoked-shape only, at most WEAK ("the TEP's shape", not a state).
- K4: twin-1 test fails (M not > 0 at p < 0.01) -> KILLED (amplitude twin).
- K5: GATE AUC < 0.80 -> STOP.
- K6: median D2_UBM(premotor) < 0 in ds008037 while D_UBM > 0 in ds002094 -> non-generalising, at most WEAK.

Verdict, in order: K5 -> STOP (reported as NULL-untestable). P1a fails -> NULL. K2 or K4 -> KILLED.
K1, K3, K6, P1b fail, P2 fail or P3 fail -> WEAK. Otherwise STRONG.
If ds008037 cannot be completed in the time box, P2/P3/K2/K6 are "not run" and the best possible verdict is WEAK.

## 7. Figures and outputs

- Per-person D (UBM, PERM, HAND) for ds002094 and D2 for ds008037.
- Active vs control (ds008037): per-person S(post) for premotor vs control.
- Time course: mean S and P(N2) across people for 2-s windows starting at -2.03 + 0.25k s, k = 0..16 (ds002094;
  windows spanning the pulse contain the interpolated -5..+30 ms segment; descriptive only).
- results/*.csv with per-pulse scores, per-person summaries, all test statistics.

## 8. Time box and deviations

Start 03:29 UTC. Freeze analysis code at 09:30 UTC; report whatever is complete by 11:30 UTC.
Any change after the hash is logged in docs/05_deviations.md with time and reason, and the pre-registered version is
always reported alongside.
