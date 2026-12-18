# Deviations from docs/04_preregistration.md

Pre-registration SHA-256 in docs/00_hashes.txt (hashed 13:34:29 UTC, committed locally and uploaded to Drive at 13:34 UTC, before the first waveform download at 13:34 UTC). Each entry is written before the results it could affect are read.

## D0 (13:40 UTC): header timestamp

- The pre-registration header says "about 13:45 UTC". It was actually finished and hashed at 13:34 UTC (earlier, not later). The text is unchanged to keep the hash valid.

## D1 (14:12 UTC): dry run and what it exposed

- Dry run on NC 2010 windows only (5,350 traces), with magnitudes permuted (seed 99) and a fake "SC" copy of the same file, 3-10 null reps, 50-100 bootstraps. Purpose: check that every code path runs. All model metrics were at chance (R^2 ~ 0, AUC ~ 0.5) and all deltas within +-0.012, as expected for scrambled labels. Dry-run outputs were deleted.
- Label-free numbers seen: UBM-only -> log snr CV R^2 = 0.895 on NC 2010, and UBM-only -> each HAND_RATIO feature R^2 between 0.44 and 0.94 (band-wise SNR 0.86-0.94, peak-over-MAD 0.93). Also the NC 2010 magnitude-type mix (D 5,072, L 169, W 109). No analysis choice was changed after this.
- Added a `--quick` flag (skips leak and sensitivity fits) used only for the dry run.
- Observation, no change: with scrambled labels the M >= 3 subset delta can move by about +-0.01 by chance on 238 traces. The shuffled null (200 reps) is the guard for this in the real run.

## D2 (14:12 UTC): extraction yields

- HH traces kept after rule 6 (three finite, non-zero components): NC 2010 5,388 (metadata 5,430), NC 2011 8,161 (8,175), SC 2011 31,010 (31,066).
- NC 2014 16,109 (metadata 16,248), SC 2009 33,158 (33,295), NC 2021 21,459 (21,710). All six pre-registered year files were downloaded (51.6 GB, finished 14:35 UTC) and each was deleted after windowing. No download was blocked; Hugging Face printed an anonymous-download quota warning once but did not throttle.

## D3 (15:23 UTC): after results

- No analysis choice was changed after the real results were read. The verdict is computed by `verdict()` in code/analysis.py, which encodes the pre-registered order (K1, K4, K2, K3, K5).
- Cosmetic only: figure label positions were moved to stop text overlapping (code/figures.py).
- SC hit the 60,000-trace CPU cap (64,168 traces before it); the label-blind crc32 event hash kept 60,116.
