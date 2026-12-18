# W3 drowsy driving: pre-registration

Idea scout #37 "N1 before lane departures", launched as "drowsy before you drift".
Written and hashed (docs/00_hashes.txt) before any analysis was run on real data.

**State of the data when this was written.** Label files (events.tsv) for ds004120, ds004121 and
ds004118 had been downloaded and counted (results/label_survey_*.json). The seeded sample draw was
done from those counts (code/selection.py, results/selection.json). The download/build pipeline
(code/run_build.sh) had started at 02:17 UTC: it downloads, flat-screens, re-references and embeds
recordings. **No feature had been compared with any label**, no model had been fitted on real data,
and the analysis script had only been run on synthetic data (results/dryrun_synthetic.json).

## 1. Question

Do frozen UBM features of the EEG in the 30 s before a lane departure predict that departure better
than a fatigue expert's handcrafted set (blink rate/duration, eye-closure proxies, alpha, theta,
theta/alpha, steering and lane variability), with whole drivers held out?

## 2. Data

**Primary: ds004120 BCIT Baseline Driving** (OpenNeuro CC0, s3.amazonaws.com/openneuro.org).
60-70 min (T1 some 46 min) simulated drives with lateral perturbations. Lane departure = event 4220
(right of lane) or 4230 (left of lane). Continuous lane position (LN), steering angle (ANG) and speed
(SP) channels.

- **Sites.** T1 Aberdeen (64-ch BioSemi, 2048 Hz), T2 Teledyne (64-ch, 1024 Hz), T3 Louisville
  (BioSemi 256 named A1..H32, 1024 Hz; mapped with MNE's `biosemi256` montage).
- **T2 is excluded.** Its departures come every ~7-15 s (high perturbation rate), so almost no departure
  has 30 clean seconds before it (label survey: 0-20 pairs, median 1). Decided from label counts only.
- **Eligibility.** ses-01 run-1, site T1 or T3, drive ≥ 40 min, ≥ 15 departure/control pairs under the
  rule in §3, not sub-04 (known flat). Pool: 14 T1, 51 T3.
- **Draw** (numpy default_rng(37), permutation per site): 8 T1 + 14 T3 = **22 drivers**. Listed in
  results/selection.json with ordered reserves.
- **Replacement rule.** A drawn file is replaced by the next reserve from the same site if: ≥50% of its
  EEG channels are flat (median 10-s SD < 0.5 µV over 20 evenly spaced blocks), or fewer than 15 of the
  19 10-20 targets are available, or vertical EOG or LN/ANG is flat. Replacements are logged in
  docs/03_deviations.md.

**Second dataset: ds004118 BCIT Calibration Driving** (CC0). 15-min drives, steering only.
ds004121 Mind Wandering was checked first and is unusable for this design: departures every ~7 s,
0-1 pairs per run (label survey). **Caveat: ds004118 is the same consortium, the same three sites and
simulator, and many of the same people** (Calibration preceded Baseline in every session). To keep some
independence, the second set uses only people (legacy lab IDs) **not** in the primary draw or its
first three reserves per site: the first recording per person with ≥ 6 pairs, seeded order, 20
recordings (results/selection.json `second`). Models are trained on all 22 primary drivers and
applied unchanged.

**Sleep probe training: ds005555 BOAS** (CC0). 20 people (one night each, seeded draw:
results/boas_subjects.txt), PSG F3 F4 C3 C4 O1 O2, human majority stages (`stage_hum` 0 W, 1 N1,
2 N2, 3 N3, 4 REM; 8 dropped), 8-s windows at epoch onset + 11 s, caps W 120 / N1 all / N2-N3-REM 100,
as in CHECK #89.

## 3. Windows

- **Departure window**: the 30 s before a departure onset t, [t−30, t). Eligible if t−30 is ≥ 60 s
  after the drive start (first 1211/3111 event), no other departure onset in [t−30, t), and no 4200
  (lane not measured) or 5231 (EEG failure) marker inside. At most 40 departures per recording
  (seeded random subset).
- **Control window**: [c−30, c) from the same recording, with c on a 1-s grid, no departure onset in
  [c−30, c+10], |c−t| ≤ 300 s (time-on-task matched), no overlap (≥ 30 s apart) with any departure
  window or other control. The closest valid c to t is taken. Departures without a valid control are
  dropped. One control per departure, so every recording is balanced.
- **Reference tiles** (label-free, for z-scoring): consecutive 30-s tiles from drive start + 60 s to the end.
- **UBM input**: 19 10-20 channels (Fp1 Fp2 F7 F3 Fz F4 F8 T7 C3 Cz C4 T8 P7 P3 Pz P4 P8 O1 O2;
  on the 256 cap the nearest non-flat electrode by direction), average reference over all non-flat cap
  channels, resampled to 200 Hz, positions from `standard_1020`, then the official UBM processor
  (its own notch, filter and per-recording scaling). Each 30-s window → 4 windows of 8 s starting at
  −30, −22, −14, −8 s; readout = token mean per 8-s window, averaged over the 4. One 8-s window at the
  start of each reference tile.
- **UBMz**: each embedding dimension z-scored per recording with the reference-tile windows. UBMz is
  the primary UBM block; raw UBM is a secondary.

## 4. Features

**HAND** (24 features per 30-s window; code/w3lib.py `hand_segment`):
- Eyes (VEOG = UVEOG−LVEOG, HEOG = LHEOG−RHEOG, 0.1-10 Hz): blink rate/min, mean blink duration
  (width at half prominence), fraction of blinks > 0.3 s, PERCLOS-like proxy (summed blink duration /
  window), slow-eye-movement relative power 0.1-0.6 Hz for VEOG and HEOG. Blink threshold = median +
  4 robust SD of the whole recording's VEOG.
- EEG (19 ch, 0.5 Hz high-pass, 60 Hz notch): log alpha 8-12 Hz posterior (O1 O2 Pz P3 P4), log theta
  4-7 Hz fronto-central (Fz Cz F3 F4 C3 C4), log theta/alpha, relative alpha, relative theta, log
  delta, log beta, log broadband 1-45 Hz (level), log line length.
- Vehicle: lane SD, steering SD, steering-velocity SD, mean |lane position|, mean and SD of speed.
- Context: time on task (min), number of perturbation onsets (1111/1121) in the window, seconds since
  the last perturbation (cap 60).

**HANDz**: every HAND feature z-scored per recording with the reference tiles. **HAND**: raw.

**N1 score** (secondary H3): a 5-class logistic probe (balanced, standardised token-mean UBM-small
embeddings of the 6 sleep channels) trained on all 20 BOAS people; P(N1) on each driving 8-s window
of the same 6 channels (sliced from the 19-channel processor output), averaged over the 4 windows,
z-scored per recording with reference tiles. Sanity gate: person-grouped 5-fold N1-vs-rest AUC on
BOAS ≥ 0.70, else H3 is reported but flagged as uninterpretable.

## 5. Encoders

`small` (primary) and `base` (pre-registered secondary arm), plus PERM twins of each (every parameter
tensor's entries permuted, torch.Generator seed 7, as round 1/CHECK). Extra small arms: EOG-regressed
windows (K1a) and the 6 sleep channels (H3). CPU only.

## 6. Models and evaluation

- Model: StandardScaler on the UBM block → PCA-32 (fitted on training drivers) → concatenated with
  HAND columns → StandardScaler → L2 logistic regression, class_weight balanced, C ∈ {0.01, 0.1, 1}
  picked by inner GroupKFold(5) over training drivers (mean fold AUC).
- **Leave-one-driver-out (LODO)** over the 22 drivers. Each held-out driver gets its own AUC (its
  windows are balanced 1:1). Pooled AUC is reported too.
- **Statistic**: mean over drivers of the per-driver AUC difference, Δ.
- **p-value**: one-sided sign-flip permutation over drivers (20,000 flips) for Δ > 0.
  **CI**: 2,000 driver bootstrap resamples.
- **Shuffled-label null** (primary only): 200 reps, labels swapped at random within each
  departure/control pair, both models refitted LODO; report p for the UBM+HANDz AUC and for Δ.
- **Within-driver secondary**: per driver, 5-fold over pairs (a pair stays together), PCA-8, C 0.1.

## 7. Hypotheses

Confirmatory family (Holm over 3, α 0.05, one-sided):
- **H1 (primary)**: AUC(UBMz-small + HANDz) > AUC(HANDz), LODO, mean per-driver Δ.
- **H2 (secondary arm)**: AUC(UBMz-base + HANDz) > AUC(HANDz).
- **H3 (secondary)**: AUC(HANDz + N1 score) > AUC(HANDz).

Reported, not in the Holm family: raw `UBM+HAND vs HAND` (small, base); `small+EYEEEGz vs EYEEEGz`
and `base+EYEEEGz vs EYEEEGz` (the EEG/eye-only question); UBMz alone; PERM comparisons; within-driver.

## 8. Kill tests

Each applied to whichever of H1/H2 passes Holm.
- **K1a EOG-regressed**: re-embed small on EEG with VEOG/HEOG regressed out (per-recording least
  squares, high-passed). Kill if Δ_reg < 0.5·Δ or Δ_reg's CI includes 0.
- **K1b EOG-gated**: keep pairs whose both windows are ≤ the recording's 75th percentile of reference-tile
  EOG RMS (drivers with ≥ 3 such pairs). Kill if Δ's CI includes 0 or Δ < 0.5·Δ (small).
- **K2 time on task**: TOT-only model mean per-driver AUC must be < 0.60, else the matching failed and
  the run is flagged (not a UBM kill).
- **K3 steering alone**: AUC(STEER) reported; `small+STEER vs STEER` reported.
- **K4 PERM**: Δ_arm − Δ_arm_perm must have a CI above 0; kill otherwise.
- **K5 flat files**: rerun on files with zero flat cap channels; kill if Δ's CI then includes 0
  while the full sample's did not, or Δ changes sign.
- **K6 single driver/site**: kill if dropping the top driver puts Δ's CI on 0, or the top driver holds
  > 50% of the summed positive Δ, or one site has Δ ≤ 0.
- **K7**: site decodability AUC of UBMz vs HANDz features, reported (W3 lesson).

## 9. Second dataset

Train each model on all 22 primary drivers; score each ds004118 recording. Per-recording AUC and
Δ (mean, bootstrap CI, sign-flip p), plus pooled AUC. **Replicates** if Δ (H1 arm) > 0 with sign-flip
p < 0.10 (low power: 6-11 pairs per recording, 15-min drives with little fatigue).

## 10. Verdict rules

- **STRONG**: H1 or H2 passes Holm; Δ ≥ +0.02 with CI above 0; shuffled null p < 0.05; K4 passes;
  no kill test fires; replicates on ds004118.
- **WEAK**: H1 or H2 passes Holm and no kill test fires, but Δ < 0.02, or no replication.
- **NULL**: neither H1 nor H2 passes Holm (H3 alone passing → NULL with a note).
- **KILLED**: H1 or H2 passes Holm but a kill test fires.
- **BLOCKED**: fewer than 15 usable primary drivers after replacements.

## 11. Power

Unit = driver, n = 22. Per-driver Δ SD is unknown; past CHECK runs suggest 0.03-0.05. For a true
Δ = +0.02, one-sided α 0.05: power ≈ 0.93 (SD 0.03), 0.76 (SD 0.04), 0.59 (SD 0.05). At the
Holm-worst α 0.0167 and SD 0.04: ≈ 0.59. For Δ = +0.03 and SD 0.04: ≈ 0.96 (α 0.05). This run can
reliably see +0.03 and has a coin-to-good chance at +0.02. The achieved SD will be reported.

## 12. Predicted numbers (before seeing anything)

Mean per-driver LODO AUC: HANDz 0.86, HAND 0.84, STEER 0.84, TOT 0.52, EYEEEGz 0.60, UBMz-small
alone 0.62, UBMz-small+HANDz 0.863 (Δ +0.003), base Δ +0.005, PERM Δ ≈ 0, N1 Δ ≈ 0,
`small+EYEEEGz vs EYEEEGz` +0.02. **Predicted verdict: NULL** (UBM's gain, if any, is swamped by
vehicle features that see the drift directly).

## 13. Fixed implementation

code/events.py (window rule), code/w3lib.py (HAND, PERM, embedding), code/build_rec.py,
code/build_win.py, code/embed_rec.py, code/build_boas.py, code/analysis.py, code/selection.py;
hashes in docs/00_hashes.txt. Any later change is logged in docs/03_deviations.md with a time stamp
and a note on whether it was made before or after seeing results.
