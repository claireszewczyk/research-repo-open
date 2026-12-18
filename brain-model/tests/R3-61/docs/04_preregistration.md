# R3-61 pre-registration: does a human-only sleep probe read worm sleep?

Written 2026-12-16, before any data was downloaded or read in this session (session clock start 03:26:52 UTC).
Its SHA-256 is recorded in `docs/00_hashes.txt` and committed together with this file. Any later change is
logged in `docs/05_deviations.md` with a timestamp, before the result it could affect exists.

## Disclosure of prior exposure

The idea-scout session (16 Dec 2026, earlier the same night) downloaded
`qsimeon/celegans_neural_data/worm_data_short.parquet` and looked only at metadata: source names, worm counts per
`raw_data_file`, neuron-name coverage (AVAL, RIS, VB2, RMED, URYDR, AVAR, AIBR, ALA, URYDL, AIBL, RIML, RID present
in >= 80 % of Nichols worms), the sampling interval (0.25 s Nichols, 0.5 s Skora) and that an 8-neuron, 20x
speed-up embedding gives 5-6 finite windows per worm. It computed no separability or effect size. I (this session)
have read only the scout's written summary (`ideas.md` row 61, `feasibility.md` section 1). I have not seen the
BOAS channel list or events file.

## Hypothesis

A five-class sleep-stage probe trained only on human PSG EEG, on frozen UBM ("small", EEG) token-mean features,
gives C. elegans whole-brain calcium traces (sped up into the EEG band and fed through the EEG input layer) a higher
NREM score in lethargus than in pre-lethargus worms (Nichols2017), and in starved than in fasted worms (Skora2018).
No worm label is used to train or tune anything.

## Data

- Worm primary: `worm_data_short.parquet`, `source_dataset == "Nichols2017"`, `raw_data_file` in
  {n2_let, n2_prelet, npr1_let, npr1_prelet}. Lethargus = `*_let` (label 1), pre-lethargus = `*_prelet` (label 0).
  Columns used: `original_calcium_data`, `original_time_in_seconds` (never the smoothed/resampled columns).
- Worm second: same file, `Skora2018`, `WT_starved` (label 1) vs `WT_fasted` (label 0). Caveat stated in every
  write-up: same lab (Zimmer), different paper and paradigm.
- Human: OpenNeuro ds005555 (BOAS, CC0), `acq-psg` EDF and the human-scored stage column of the `acq-psg`
  `_events.tsv`. The headband `stage_ai` column is never used. Robustness copy: ds006695 (only if time remains
  after all primary, kill and control analyses).

## Fixed choices

### Montage (worms)
- Candidates, in this fixed tie-break order: AVAL, AVAR, VB2, RMED, URYDL, URYDR, AIBL, AIBR, RIML, RID.
- Coverage = number of worms (all 44 Nichols + 12 Skora worms) whose labelled neurons include the name. The 8
  candidates with the highest coverage form the main montage (ties broken by the order above). This is computed
  once from neuron names only, before any trace value is read, and written to `results/montage.csv`.
- RIS and ALA are banned from the main montage.
- A worm with fewer than 6 of the 8 montage neurons is excluded from every analysis that uses the main montage.
  Missing montage neurons in an included worm are dropped (the encoder receives fewer channels; features are the
  token mean over the channels present). Neurons duplicated within one worm: the first row is used.
- A neuron trace with > 20 % non-finite samples counts as missing; otherwise non-finite samples are linearly
  interpolated.

### Electrode list and neuron-to-electrode map
- Electrode list L: the EEG channels present in **all** BOAS acq-psg files used, intersected with the preference
  list [C3, C4, F3, F4, O1, O2, Fz, Cz, Pz, T7, T8, P3, P4], taking the first 8 in that order. Channel names are
  normalised (strip reference suffixes such as "-M2", "-A1", case-insensitive). If BOAS PSG offers fewer than 8 such
  electrodes, the human probe and the worm montage both use all of them (minimum 6) and the worm montage is the top
  K = |L| candidates by coverage (logged as a deviation, not a choice).
- Fixed map (neuron -> preferred electrode): AVAL->C3, AVAR->C4, AIBL->F3, AIBR->F4, URYDL->O1, URYDR->O2,
  RMED->Fz, VB2->Cz, RID->Pz, RIML->T7. If the preferred electrode is not in L, the neuron takes the first unused
  electrode in L, going through montage neurons in coverage order. The realised map is written to
  `results/montage.csv` before any embedding.
- Positive control map: RIS's single trace is copied to every electrode in L.

### Speed-up and windows
- Primary speed-up 20x: Nichols native 4 Hz is declared as 80 Hz; Skora native 2 Hz is declared as 40 Hz (same
  physical speed-up). Sweep {5, 10, 20, 40}, all reported in full.
- Before windowing, every trace is resampled onto its worm's uniform native grid (median dt) by linear interpolation.
- Windows: 8 s of declared time, non-overlapping, starting at sample 0; a trailing partial window is dropped.
- Per-worm, per-neuron robust scaling over the whole recording: (x - median) / (1.4826 MAD), then multiplied by
  20e-6 (EEG-like volts). The same per-recording, per-channel scaling (computed over the whole night) is applied
  to human channels.
- Arrays are wrapped as `mne.io.RawArray` with the electrode names from L and montage `standard_1020`, then passed
  through `universal_brain.load_processor("small", device="eeg")` (resample to 200 Hz, 50/60 Hz notch, low-pass) and
  `load_encoder("small", device="eeg")`. Known consequence stated up front: at 40x the notch lands on 1.25/1.5 Hz
  of worm time; at 20x it lands at 2.5/3 Hz, above the native 2 Hz Nyquist, so it removes nothing real.

### Human probe
- Subjects processed in sorted subject order, one Python process per subject. The probe uses every subject whose
  features are finished 3 h 15 min after session start (minimum 30 subjects; if fewer, wait until 30 are done).
- Epochs: 30-s human-scored epochs, stages W/N1/N2/N3/REM (an R&K "4" is merged into N3; unscored, movement and
  artefact epochs are dropped). Per subject, up to 40 epochs per stage are sampled at random (seed 0); from each the
  middle 8 s is taken as one window.
- Features: token mean (over all channel x time tokens) of the frozen encoder output, 384-d.
- Split: subjects split 80/20 at random (seed 0). Probe = StandardScaler + multinomial LogisticRegression
  (C = 1.0, class_weight = "balanced", max_iter = 3000, lbfgs), fitted on the 80 % training subjects. The same
  fitted probe is used for the S1 gate and applied unchanged to every worm condition.
- **S1 gate (K7):** on held-out subjects, AUC of P(N2)+P(N3) for wake (W) vs NREM (N2+N3) >= 0.85, or stop and
  report. (Also reported, not gating: with N1 counted as NREM; 5-class balanced accuracy.)

### Worm score
Per worm: mean over its windows of P(N2)+P(N3).

### Controls
- **PERM:** the same encoder with every parameter tensor's entries permuted in place (torch generator seed 7);
  probe re-fitted on the same human training windows; applied to worms the same way.
- **HAND:** per channel, on the same windows after the processor: log band power delta 0.5-4, theta 4-8, alpha
  8-12, sigma 12-15, beta 15-30 Hz (Welch, 2-s segments), 1/f slope (log-log fit 1-30 Hz), log variance,
  log line length, Hjorth mobility and complexity; averaged over channels (10-d). Same probe recipe, same human
  training subjects.
- **Direct worm summary scores** (unsupervised, montage neurons, raw `original_calcium_data`, native time, per worm):
  mean activity, mean variance, mean 0.01-0.1 Hz power (Welch, 200-s segments or the full trace if shorter),
  mean pairwise Pearson correlation. Their direction is not known in advance, so each is reported as
  max(AUC, 1 - AUC), which favours the twin.
- **Shuffled null:** lethargus labels permuted across worms within genotype, 5,000 reps (seed 1).

## Predictions (Nichols, primary 20x)
- **P1 (primary):** AUC of the UBM worm score, lethargus (positive) vs pre-lethargus, pooled over genotype,
  > 0.5 with one-sided permutation p < 0.01 [(1 + #null >= observed) / 5001], AND AUC(UBM) - AUC(PERM) >= 0.05 and
  AUC(UBM) - AUC(HAND) >= 0.05, each with a stratified worm bootstrap 95 % CI (2,000 reps, seed 2) excluding 0.
- **P2:** AUC > 0.5 within N2 and within npr-1 separately.
- **P3 (descriptive, n = 12):** Skora starved > fasted, AUC > 0.5, at 20x.

## Boring twins
1. Global quiescence: HAND probe and the four direct summary scores (K1).
2. Spectrum only: channel-independent phase randomisation (each neuron gets its own random phases; 10 surrogate
   sets, seeds 100-109); joint phase randomisation (one random phase vector shared by all channels) as comparison.
   Ruled out only if mean independent-surrogate AUC <= AUC(UBM) - 0.05 (K2).
3. Sleep neuron: RIS and ALA banned from the main montage; RIS-only is the positive control (K6).
4. Electrode mapping: 20 random neuron-to-electrode permutations (seed 11). Spread = max |AUC_perm - AUC_primary|.
   <= 0.05: ruled out. 0.05-0.10: reported, verdict capped at WEAK. > 0.10: KILLED (K4).
5. Length / normalisation leak: every worm cropped to its first k windows, k = minimum window count over included
   worms; AUC recomputed. If it falls more than 0.05 below the primary AUC, verdict capped at WEAK.

## Kill tests
- K1: HAND AUC >= UBM AUC, or any direct summary score's max(AUC, 1 - AUC) >= UBM AUC -> at most WEAK.
- K2: mean independent-phase-randomised AUC within 0.05 of UBM AUC -> "spectrum only", at most WEAK.
- K3: effect only at a non-primary speed-up -> reported, not claimed (verdict follows the primary).
- K4: electrode-mapping spread > 0.10 -> KILLED.
- K5: within-genotype AUCs on opposite sides of 0.5 -> NULL.
- K6: RIS-only positive control AUC < 0.70 -> pipeline broken; stop and say so.
- K7: S1 fails -> stop.

## Verdict rule
- STRONG: S1 and K6 pass; P1 met in full; P2 met; no K1-K5; twins 4 and 5 within limits.
- WEAK: P1's AUC > 0.5 with p < 0.01, but a margin, P2, K1, K2, twin 4 (0.05-0.10) or twin 5 fails.
- NULL: P1 p >= 0.01 or AUC <= 0.5, or K5.
- KILLED: K4.
- If K6 or K7 fires, no verdict on the hypothesis: reported as "not testable: pipeline stop" (filed as NULL).
P3 is descriptive and does not move the verdict.

## Time box
8 h wall clock from 03:26:52 UTC; analysis frozen at 09:27 UTC and written up with whatever exists.
Order of work: human downloads and features first (slow), worm analyses in parallel.
