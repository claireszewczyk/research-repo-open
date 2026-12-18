# Deviations (logged before looking at affected results)

## D1 (logged 2026-12-17 ~22:55 UTC, before any brain-speech fit). K3 metric and the alpha criterion are made concrete
- K3 (13-s spaced test segments) leaves about 20 test segments per subject in B and about 70 in A, so N = 50 candidates is impossible in B. K3 uses **full-pool top-20%** (true segment ranked in the top round(0.2·n) of all spaced test segments; chance 0.20) in both datasets. The rule is unchanged: the difference must be > 0 and ≥ 50% of the main within-subject difference.
- The pre-registration says alpha is "chosen on the validation split" but gives no criterion. Criterion: **validation top-10@50** (20 draws), the same metric as the primary. Ties go to the larger alpha.
- Validation segments use the test stride (3 s, non-overlapping).

## D2 (logged ~23:18 UTC, before any real fit). Null draws
- The shifted-alignment null uses 2 random candidate draws per rep (the observed score uses 20) for compute reasons. The metric is the same (top-10@50). With 200 reps this averages over 400 draws per subject, and the group mean is averaged over subjects as well.

## D3 (logged ~00:05 UTC 18 Dec, before any HAND-full result was computed). HAND-full float16 overflow
- ds004408 raw floats are scaled about 1e8 above physiological µV (header: 0.1 µV resolution, IEEE float32; values ~4.5e10). The spectrum and channel correlations are normal, so it's a units issue only. The 1–8 Hz HAND-full series (~1e7) overflowed float16 storage and became inf for the subjects extracted before this fix.
- The 32-channel HAND series and UBM tokens were stored as float32/normalised and are unaffected (verified: identical r to a from-raw reference path).
- Fix: store HAND-full as float32 for the remaining subjects, and recompute HAND-full only (no UBM) for the affected early subjects from re-downloaded raw.
- Debugging note (not a deviation): sub-001's near-chance results prompted a bug hunt. A textbook 128-ch 64-Hz backward model from raw gives envelope r = 0.11 on sub-007, and my pipeline features reproduce it exactly (r = 0.11, feature correlation 1.000). 32 ch → 0.09; log-mel envelope target → 0.07. sub-001 and sub-002 track weakly (r ≈ 0.01). No change to the primary pipeline.

## D4 (logged ~04:20 UTC 18 Dec, after seeing primary results; POST HOC, not part of the verdict)
- Post-hoc sensitivity check: the pre-registered target whitens the 64 PCs (each scaled to unit variance), which may handicap the near-chance HAND baseline more than UBM. Rerun best UBM, best HAND and matching PERM with an **unwhitened** PCA target (PCs keep their variance), same splits, alphas and metric. Reported separately and labelled post hoc. The verdict stays on the pre-registered pipeline.
- Note on B: raw and z arms are numerically identical. This is expected, not a bug: one recording per subject makes per-recording z-scoring an affine map that the ridge's train standardisation removes.

## D5 (logged ~04:45 UTC 18 Dec). Cross-subject A rerun at a lower memory footprint
- The secondary cross-subject run for A was killed by the kernel (out of memory, 8.6 GB) after 4 of its 15 folds (best_ubm only; those fold means were 0.240, 0.226, 0.234, 0.229). It is rerun with training/valtrain segments thinned to a **3-s stride** (was 2 s) and saved after every fold. B kept the 2-s stride. HAND/PERM cross-subject results for A had not been seen.
