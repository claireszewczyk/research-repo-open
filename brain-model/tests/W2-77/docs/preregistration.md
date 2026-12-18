# W2 #77 pre-registration: does a human motor probe on frozen UBM features read a monkey's hand?

Written 16 Dec 2026, before any bulk download of primary (macaque) or training (human) signal data. Its SHA-256 is in `docs/00_hashes.txt`.

**What was opened before hashing (label checks only, no effect sizes computed):**
- Macaque ds006890 sub-monkeyc day334: the rest, reaching and pressing run-01 EDFs, plus all metadata for that day.
- Human ds004770 sub-10: the task and base EDF annotations.
- Human ds004473: the sub-1 events.tsv and electrode files (no signal).

No AUC, power difference or embedding was computed on any of them. The only signal-level check was an amplitude/unique-value read of EXT01, the interpolation mask and the trigger channels.

## 0. Swaps and facts logged before hashing (pre-data deviations from the brief)

1. **No accelerometer exists in ds006890.** The brief assumed MISC/accelerometer channels. The only MISC channels are `EXT01` (flat: one unique value in all three checked runs) and `Misc_InterpMask` (0/1 interpolation mask). TR01-TR16 are 0/1 button and trigger states. **Replacement:** movement-artefact control uses ECoG EMG-band power (150-300 Hz; hardware low-pass is 325 Hz) as the gate and matching variable, plus within-run contrasts. EXT01 is re-checked in every downloaded file and its flatness logged.
2. **Human training sets.** I scanned all 2,584 OpenNeuro S3 datasets for `/ieeg/` folders and task names. None is a dedicated motor-mapping or reach/grasp ECoG set: Miller's motor-basic and the Utrecht grasp sets are not on S3, and ds004624 is not clearly human (IACUC approval, MEF). The two chosen sets have timed motor responses and rest, from different centres:
   - **H-OHSU = ds004473** (Rockhill/Swann, Oregon Health & Science University, sEEG, 8 adults, CC0). Forced two-choice keypress task. Movement = `Response` events. Rest = inter-trial gap before the next `Fixation`. The paper reports movement-related beta and gamma in these data.
   - **H-WSU = ds004770** (Ueda/Asano, Wayne State University, Detroit, subdural ECoG, 10 children aged 9-20, CC0). Touch-screen finger taps (EDF markers 401/501). Rest = 60 eyes-open 2-s baseline windows (marker 601) in a separate `ses-base` recording. **Marker times are rounded to whole seconds** (logged; it blurs movement windows by up to ±0.5 s).
3. **No human reach, grasp or press-type labels.** Neither human set separates movement types, so the probe is movement vs rest only. "Reach vs press" can't be zero-shot. It is reported only as an exploratory description (K7).
4. **Encoder speed.** Throughput is about 8 windows/s with 4 threads but about 150 windows/s across 4 single-thread processes. Round 2's "200 windows/s" did not reproduce, so window counts are capped (section 3).
5. **Round-1 code reused:** `common.py` (`permuted()` for PERM, `holm`, `cluster_bootstrap_diff`, the AUC helper). The HAND feature set is extended (section 4) to what a motor-ECoG engineer would use. Round 1's 9-feature HAND has no high-gamma or beta-desynchronisation features.

## 1. What a skeptical reviewer and an artefact hunter would insist on (folded in)

- **Foundation-model-transfer reviewer:**
  - Zero-shot must mean no monkey labels anywhere: probe weights, hyperparameters, channel choice and normalisation are all fixed on humans or label-free.
  - Beating chance is worthless. It must beat scrambled weights (PERM) and an expert feature set trained on the same humans.
  - Per-session normalisation must be label-free.
  - Report per-day results and the spread, not one pooled number.
  - Show it with each human centre alone.
- **Artefact-hunting signal engineer:**
  - Rest comes from a separate run, so run, time and attention are confounded with the label. Demand a within-run contrast.
  - Reaching for food means chewing and jaw EMG. Demand an EMG-band gate and EMG-matched windows.
  - Interpolated samples from wireless dropouts can differ by task. Gate on the interpolation mask.
  - Movement is the textbook case for beta desynchronisation and high-gamma increase. A probe on those two numbers is the baseline to beat.
  - The 10-20 positions given to a monkey grid are arbitrary. Show the result doesn't hinge on them (random remaps).

## 2. Boring twins and how each is ruled out

| Twin | What it predicts | Ruled out by |
|---|---|---|
| B1. Movement artefact (EMG, chewing, cable-free implant motion) | "Movement" windows have more broadband high-frequency power, and any detector agrees | K2a: EMG-band gate (drop windows with 150-300 Hz power above the day's rest-window 90th percentile). K2b: 1:1 EMG-band-matched movement/rest windows. UBM must keep AUC ≥ 0.60 and lose ≤ 0.10. |
| B2. Run / time-of-day / session drift (rest run vs task run) | Separates "runs", not movement | K1: within-run contrast (movement vs inter-trial windows in the same task run). Per-day label-free z-scoring. Every day is a held-out group (no monkey training at all); per-day AUCs and day-number trend reported. |
| B3. Simple beta desynchronisation or high-gamma increase | HAND, BETA-only or HG-only equals or beats UBM | T3 (UBM > HAND), T4 (UBM+HAND > HAND), and BETA-only and HG-only probes reported. HAND must lose for any positive verdict. |
| B4. Arbitrary montage | The result depends on the chosen grid-to-10-20 mapping | K5: 20 random remaps. |
| B5. Architecture prior, not learned weights | PERM matches UBM | T2 (UBM > best of 3 PERM seeds). PERM reported next to UBM in every table. |
| B6. Dropout / interpolation | Windows with interpolated samples differ by task | Exclude windows with > 1% interpolated samples (all analyses). |

## 3. Data and windows

**Primary (test only, never used for fitting):** ds006890, CC BY 4.0, two macaques (sub-monkeyb, sub-monkeyc). These 29 day×task units come from `docs/macaque_days.json`, chosen deterministically from the file listing as up to 8 evenly spaced eligible days per monkey×task. Eligible means run-01 of that task and run-01 of rest both exist on the day with events.

- monkeyb reaching: day29, 350, 380, 408, 441, 468, 497, 524
- monkeyb pressing: day24, 45, 52, 161, 203 (all 5 eligible)
- monkeyc reaching: day229, 279, 293, 334, 369, 413, 439, 469
- monkeyc pressing: day05, 82, 237, 295, 319, 350, 420, 466

Window rules (all 2.0 s):
- **Movement:** [t − 0.5, t + 1.5] for each `movement_start` (and `movement_done` if no start exists) in task run-01. At most 60 per run, taken in order.
- **Rest:** non-overlapping 2-s windows from the rest run's `rest_start` onset to onset + duration. At most 60.
- **Inter-trial (K1 only):** for each gap between consecutive movement onsets ≥ 6 s, one window [prev + 3.0, prev + 5.0]. At most 60.
- **Exclusions:** windows with > 1% `Misc_InterpMask` samples, or with any non-finite value.

**Training (human):**
- **H-OHSU ds004473, all 8 subjects.**
  - Movement: [t − 0.5, t + 1.5] around each `Response`.
  - Rest: [F − 2.0, F] where F is the next `Fixation` onset, kept only if F − 2.0 ≥ previous Response + 2.5.
  - At most 150 of each per subject, taken in order.
- **H-WSU ds004770, all 10 subjects.**
  - Movement: [t − 0.5, t + 1.5] around each 401/501 marker, dropping a marker within 1.5 s of the previous kept one, at most 150.
  - Rest: [t, t + 2] at each 601 marker in ses-base (all).

**Channels (8 per recording; positions fixed here):** each of the 8 channels is given a 10-20 slot label. The encoder receives the standard_1020 position of that label (`channel_positions`), so labels may repeat.

- **Macaque (pre-registered mapping M0).** Left sheet (x = anterior, y = lateral): CH13 (x10, y8) → FC3, CH06 (x5, y6.5) → C3, CH02 (x0, y7) → CP3, CH08 (x5, y16.5) → C5. Right sheet (x more negative = anterior): CH29 (−10, 8) → FC4, CH22 (−5, 6.5) → C4, CH18 (0, 7) → CP4, CH24 (−5, 16.5) → C6. Reference contacts CH11 and CH27 are never used.
- **Human (label-free rule).**
  - Coordinates in mm (ds004473 ACPC metres × 1000; ds004770 as given).
  - Drop channels with status ≠ good, non-finite coordinates, or a non-ECoG/sEEG type.
  - Take the 8 contacts with the smallest distance to either hand-knob target, L = (−38, −22, 56) or R = (38, −22, 56).
  - Slot label from the contact's own coordinate:
    - hemisphere = sign of x
    - row = FC if y > −12; C if −32 < y ≤ −12; CP if y ≤ −32
    - column = 5 if |x| ≥ 50, else 3 (right hemisphere uses 4/6)
- **Amplitude:** the UBM processor scales each channel independently (checked: scaling one channel by 100 left the others unchanged and that channel's output unchanged). No extra rescaling.

## 4. Feature sets (all computed per window)

- **UBM:** `load_encoder("small", device="eeg")` on processor output for the 8 channels (2-s windows, x = (W, 8, 400)). Feature = token mean over 8 channels × 4 time tokens = 384-d (round-1 convention).
- **PERM:** the same with every parameter tensor permuted (`common.permuted`), seeds 0, 1 and 2. The primary comparator is the best of the three on the monkey primary AUC (conservative for UBM).
- **HAND (expert motor-ECoG set).** Per channel, on the raw 1000 Hz window, Welch 0.5-s segments:
  - log power in δ 1-4, θ 4-8, μ/α 8-13, β 13-30, low-γ 30-58, HG 65-115, HG2 125-175 Hz
  - relative β (β / 1-175 total), relative HG
  - log variance, line length
  - Hjorth mobility and complexity
  - 1/f slope (log-log fit 30-100 Hz, excluding 55-65 Hz)

  That is 14 per channel, pooled over the 8 channels as mean and max (28-d). It deliberately sees up to 175 Hz, which UBM's 200 Hz resampling cannot. That is the fair expert baseline.
- **BETA-only:** pooled-mean relative β (1-d). **HG-only:** pooled-mean log HG power (1-d).
- **UBM+HAND:** concatenation.
- **Normalisation (label-free):** every feature z-scored within session, over all of that session's windows (human: per subject across task and base recordings; macaque: per day across its rest and task runs).

## 5. Probe and hypotheses

**Probe:** standardised L2 logistic regression with balanced class weights. C is chosen from {1e-3 … 100} by leave-one-subject-out AUC on the human training pool only. It is fit on all human windows (both centres), then applied unchanged to the macaque. No macaque label touches any fitting or choice.

**Gate S1 (human side works):** leave-one-subject-out human AUC for UBM ≥ 0.70. If it fails, the transfer test is reported but the verdict is capped at NULL.

**Primary outcome:** macaque movement (reach + press) vs rest-run AUC, pooled over all 29 day units, with days as clusters.

**Primary family (Holm, α = 0.05, one-sided):**
- **T1:** UBM AUC > 0.5. The null is a 200-rep shuffled-label null: human labels shuffled within subject, probe refit with the chosen C, scored on the macaque. p = (1 + #null ≥ obs) / 201.
- **T2:** UBM > PERM (best seed). Day-cluster bootstrap, 2,000 reps.
- **T3 (the main test):** UBM > HAND. Day-cluster bootstrap.
- **T4:** UBM+HAND > HAND. Day-cluster bootstrap.

**Second-dataset test:** refit with H-OHSU only and H-WSU only. "Replicated" means both single-centre UBM macaque AUCs are ≥ 0.60 and UBM ≥ HAND in both.

## 6. Kill tests

- **K1 within-run:** movement vs inter-trial windows of the same task run. UBM AUC must be ≥ 0.60. HAND is reported alongside.
- **K2 artefact:**
  - (a) EMG-band gate as in B1.
  - (b) EMG-band-matched pairs: nearest neighbour within day, caliper 0.1 SD of the day's EMG-band distribution, without replacement.

  UBM must keep AUC ≥ 0.60 and lose ≤ 0.10 vs the primary.
- **K3 drift:**
  - Per-day AUCs, with the fraction of days > 0.5.
  - Spearman correlation of per-day AUC with day number.
  - Order check: the share of days whose rest run was recorded before the task run (`scans.tsv` acq_time). That confound only fails if K1 also fails.
- **K4 simple features:** BETA-only and HG-only primary AUCs. UBM must exceed both for a positive verdict.
- **K5 montage:** 20 random remaps. Each picks 8 of the 30 non-reference channels at random and a random permutation of the 8 slot labels (seeds 0-19), recomputes UBM and HAND on the macaque (human side unchanged), and takes the remap median. KILL if the median UBM AUC is < 0.60 while M0 is ≥ 0.60. The fraction of remaps with UBM > HAND is reported.
- **K6:** PERM is reported next to UBM in every table.
- **K7 exploratory (no claims):** mean P(movement) for reach vs press windows. Also a within-monkey leave-one-day-out reach-vs-press decoder (UBM vs HAND vs PERM). This is not zero-shot and is labelled exploratory.

## 7. Verdict rules

- **STRONG:** S1 passes; T1-T4 all pass after Holm; replicated; K1, K2 and K5 survive; UBM beats BETA-only and HG-only.
- **WEAK:** T1 and T2 pass and no kill fires, but T3 or T4 fails or replication is partial.
- **NULL:** T1 fails, or T2 fails (UBM no better than scrambled weights), or S1 fails.
- **KILLED:** T1-T2 pass but K1, K2 or K5 removes the effect.
- **BLOCKED:** the data can't be read or labels are missing.

## 8. Predictions (made now)

- S1 human LOSO: UBM 0.75, PERM 0.68, HAND 0.83.
- Macaque primary: UBM 0.70, PERM 0.63, HAND 0.80, UBM+HAND 0.80, BETA-only 0.68, HG-only 0.74.
- K1 within-run: UBM 0.58, HAND 0.68.
- Second dataset: H-OHSU-only and H-WSU-only UBM both 0.62-0.70.
- **Predicted verdict: NULL or WEAK.** The transfer will probably beat chance, but HAND (which sees 65-175 Hz) will beat UBM, as in every wave-1 run.

## 9. Compute plan

- One fresh process per recording for window building.
- Embeddings cached once per window set and model.
- 4 single-thread processes in parallel.
- Atomic writes.
- A synthetic dry run of the analysis (NNULL = 3) before the real run.
