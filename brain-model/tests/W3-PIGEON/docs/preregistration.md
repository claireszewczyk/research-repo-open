# Pre-registration: W3 #62 "Pigeons asleep in the scanner"

Status at hashing:
- Label files and metadata have been read (docs/01_preflight.md).
- One BOLD session (sub-29 ses-01) was embedded **without labels** as a technical dry run.
- No BOLD feature has been compared with any label.
- The power gate (G1) is **not yet run**: it is a synthetic simulation and touches no BOLD data.

Readout check: the "CHECK readout and model setup" folder was **not in Drive** at writing time (searched 2026-12-16 ~20:50 UTC). So per the brief, the primary readout is the token mean, and the secondary is the per-channel token means concatenated.

## Question
Do frozen UBM-small features of pigeon BOLD, recast as 8-channel "EEG", separate video-scored NREM from eyes-open wake (BEO) better than handcrafted physiology and BOLD summaries (HAND) do? The primary contrast is **UBM+HAND vs HAND**. REM is dropped, because REM bouts (2-13 s) are shorter than what a window needs.

## Data
- Primary: OpenNeuro ds004465 (CC0), 15 pigeons, 32 sleep sessions, video-scored labels.
- sub-52 is excluded a priori: its ses-01 NREM and REM labels are byte-identical to sub-712 ses-03.
- Secondary (zero-shot): ds003768 (CC0, Penn State EEG-fMRI sleep). Use the first 6 subjects with ≥10 W and ≥10 N2 epochs, BOLD only.

## Window and speed-up (logged before hashing, as the brief requires)
- **Primary: speed-up S = 6, window = 2.0 s of "EEG" = 12 s of scan = 3 volumes.**
  - TR 4 s → 0.667 s, interpolated to 200 Hz.
  - The BOLD band 0.017-0.125 Hz maps to 0.1-0.75 Hz. That is above the processor's 0.1 Hz high-pass, far from the 50/60 Hz notch, and under 75 Hz.
  - A 12-s span fits inside NREM bouts (median 7-44 s) and is the shortest span with more than 2 samples.
- Labels are lagged by +4 s (one TR) for the haemodynamic delay. A window counts for a state only if it lies wholly inside a lagged bout.
- Windows inside a bout are non-overlapping. Each whole session is one processor call.
- **Pre-registered speed-up sweep (K5):** S ∈ {4, 6, 8, 12} with 2-s windows, i.e. 8/12/16/24 s spans. Only S = 6 is primary.
- Channels: 8 PCA components of detrended in-brain voxels, fitted per session, labels unused.

## HAND (per window)
- Respiration rate and depth (peak count and peak-to-trough SD of the pillow trace in the window).
- Framewise displacement, estimated from frame-to-frame centre-of-mass shift and RMS intensity difference (a rigid-body realignment isn't available on a 64×64×11 surface-coil volume).
- Global signal mean and SD.
- ALFF (0.01-0.1 Hz) of the global signal from the 60 s around the window.
- Regional variance of the 8 PCs.
- Window position in the session (time since scan start). Level and duration are given to HAND, per CHECK preprocessing.

## Models and tests
- Classifier: L2 logistic regression (C = 1) on standardised features.
- Metrics:
  - (a) **Within-pigeon AUC**: 5-fold CV grouped by bout inside each pigeon, averaged over pigeons.
  - (b) **Leave-one-pigeon-out (LOPO) AUC**: pooled predictions.
- Feature sets: HAND; UBM (token mean); UBM+HAND; PERM; PERM+HAND; UBM-chan+HAND (secondary readout).
- **Primary test P1:** ΔAUC = AUC(UBM+HAND) − AUC(HAND), LOPO.
  - Pigeon-stratified bout bootstrap (2,000 reps), one-sided 95%.
  - Within-pigeon ΔAUC is reported with a one-sided t-test over pigeons.
  - UBM vs HAND and UBM vs PERM are reported alongside.
- Shuffled-label null: 200 reps, permuting labels **by bout within pigeon**.
- Holm correction over the family {P1 LOPO, P1 within-pigeon, UBM vs PERM, S1 zero-shot}.
- Thresholds:
  - STRONG = P1 Holm-p < 0.05 **and** ΔAUC ≥ +0.02 **and** all kill tests pass.
  - WEAK = ΔAUC > 0 with p < 0.05 uncorrected, or a kill test fails.
  - NULL = otherwise.
  - KILLED = a kill test removes the gain.

## Binding power gate G1 (decides BLOCKED before any BOLD-vs-label analysis)
- `code/power_sim.py` runs on the real per-pigeon counts from `results/label_census.json`.
- Settings: 200 simulations; HAND AUC 0.85; true Δ = +0.02; model correlation 0.8; within-bout ICC 0.5; between-pigeon SD of Δ 0.02; NREM capped at 150 windows per pigeon.
- **Rule:** if power for Δ = +0.02 is **< 0.80** for the primary design (BEO, S = 6, L = 12 s) under **both** test (a) and test (b), the verdict is **BLOCKED**. In that case:
  - No BOLD is analysed against labels.
  - The secondary and kill tests are not run, because they inherit the same wake windows.
- The same simulation is reported for the most generous designs (L = 8 s; and BEO+LEO+REO), to show whether any reframing would rescue it. A rescue by pooling LEO/REO would be a **different question** (one-eye-open is often unihemispheric sleep in birds), so it is reported but cannot un-block this test.
- An idealised check (ICC 0, no heterogeneity) is also reported. It doesn't count toward the gate.
- Dry-run numbers (10 simulations, for orientation only, not binding): power for +0.02 at the primary design was 0.0 (within-pigeon t) and 0.4 (pooled bootstrap); 4 pigeons eligible.

## Second-dataset test (S1, only if G1 passes)
- Train a W vs N2+N3 probe on human ds003768 BOLD through the same route. The speed-up is matched in effective sampling rate: human S = 6 × TR_h/4.
- Apply it zero-shot to pigeon windows: AUC for NREM vs BEO.
- Require that probe AUC > PERM-probe AUC and > 0.5 with a pigeon-bootstrap CI.

## Kill tests (only if G1 passes)
- K1: windows with FD < the session's median only.
- K2: respiration-only model ≥ UBM+HAND → the gain is respiration.
- K3: global-signal-regressed BOLD.
- K4: drop windows starting 0-20 s after the per-session 60-s sound phase.
- K5: speed-up sweep S ∈ {4, 6, 8, 12}; the sign of ΔAUC must hold in ≥3 of 4.
- PERM under identical preprocessing.

## Predictions
- G1 power for +0.02 at the primary design: **0.10-0.40 → BLOCKED**.
- If it ran: HAND LOPO AUC 0.85-0.90; ΔAUC(UBM+HAND − HAND) = 0.00 ± 0.03; UBM ≈ PERM.
