# Deviations log

Entries before the hash are preflight decisions, made before any features or results. Entries after the hash are marked with when they were made relative to seeing results.

## Before preregistration (preflight; no features computed)

- **P1.** ds006801 (Brain Products, 60 Hz) dropped: Fz is its online reference and is absent from the file. Replaced by ds005863, which was then also dropped (no T8; the BrainVision header points at the original file names). Replaced by ds004519, also dropped (the .set holds 864 epochs, not continuous data). Final: ds006547.
- **P2.** The subject filter changed to require `^sub-` (ds007609 has a `derivatives/` tree that matched).
- **P3.** EGI-129 mapping uses the standard published 10-20 equivalents instead of nearest-neighbour (nearest-neighbour drifted by one electrode for T7/T8/P4).
- **P4.** A BrainVision header pointer patch was added (applies to any vhdr whose DataFile names a non-BIDS file).
- **P5.** ds003775's EDF reports values around 10^9 µV (unit/scale problem in the shared file); ds002778 carries BioSemi DC offsets of several mV. Both are left as is: the DC removal and Z step handle them, and they are exactly the giveaways that L0 exposes.
- **P6.** ds005815 `rest1` is 87 s long, not 122 s as the sidecar says, giving 77 s (9 windows) per recording.

## After preregistration
- **D1 (made before any real analysis).** analyze.py was hashed about 30 minutes after the preregistration, once a smoke test on random fake features (scratch only) had passed. Changes from that test were engineering only:
  - outer folds run in parallel (joblib), with LightGBM n_jobs = 1
  - a `--quick` mode with a tiny grid, used only for smoke tests
  - a `PC_WORK` / `PC_RES` path override

  pclib.py's hash is unchanged: the path override was already in the version hashed at preregistration. The smoke test showed that leave-one-dataset-out with dataset-level labels gives below-nominal chance on random features (BA 0.08-0.15 against a nominal 0.25). The shuffled-label null, not 0.25, is therefore the operative chance line. This was already part of the pre-registered tests; the observation is recorded here before any real results.
- **D2 (during the build, before any analysis).** A float-precision bug in `load_18` crop (tmax a hair past the end of file when the file is shorter than 190 s) failed 2 ds005815 recordings. Fixed by clamping tmax to the last sample, and the 2 recordings were rebuilt. No other recording is affected: their crop end is unchanged. pclib.py re-hashed in 00_hashes.txt.

## Post-hoc (written after seeing the results; none of this changes the verdict)

- **H1.** A dataset-level shuffled-label null for T4 (reference class), which the preregistration did not include (`code/posthoc_t4_null.py`, `results/posthoc_t4_null.json`). Written because T4 was the only target where UBM beat HAND with a bootstrap CI above zero.
- **H2.** T4 per-dataset predictions (`results/posthoc_t4_per_dataset.json`). These showed that the T4 signal is largely a BioSemi signal (see results.md).
- **H3.** The predicted T1 accuracy (about 0.90) was too high. The FULL harmonisation removes more dataset identity than expected (UBM-base 0.93 at L0 against 0.73 at FULL). Noted, not corrected.
