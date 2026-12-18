# Deviations from the pre-registration

Each entry is written before looking at the affected results.

## D1 (2026-12-17, before any fit): HAND extraction chunked
The first HAND extraction ran out of memory (float64 epochs for all 24,648 trials x 63 channels at once). `hand_features` now builds epochs in chunks of 2,000 trials in float32. The features are defined exactly as pre-registered (16 x 50-ms bins 0–800 ms after 0.1–40 Hz, plus 4 log band powers over 0–1 s). Implementation only; no results had been seen. New code hash in 00_hashes.txt.
## D2 (2026-12-17, after sub-02's phase-1 run, before any group number or other subject's fit): float32 eigendecomposition
The ridge solver's eigendecomposition of X'X now runs in float32 instead of float64 to cut runtime (the 6,144-feature base `reg` arm took about 5 min per subject). Ridge α is at least n x 10^-3 ≈ 20, far above float32 eigenvalue error, so predictions are unchanged to the precision that matters. Sub-02 was rerun with the new solver so that all subjects use the same code. Speed only.
## D3 (2026-12-17, before any group number): hubness diagnostic implemented
The pre-registered hubness report (secondary) was added to `analyze.py` as two numbers per arm: the largest fraction of image-averaged queries in which a single candidate lands in the top 5, and the number of candidates that never land in the top 5. Descriptive only.
## D4 (2026-12-18, before any group number): windows that run past the end of a recording
Sub-10's recording ends 1.8 s after its last stimulus, so the planned final 8-s window overran it and extraction stopped on an assertion. Now any over-running window is pulled back by a whole number of 0.5-s patches. Every stimulus stays exactly on a patch boundary (alignment error ≤ 1 ms, the event clock's resolution), and the patch index may now reach 14 (patches 14 and 15 still cover 0–1 s after onset). Subjects without an overrun get exactly the same plan as before (checked), so earlier extractions are unchanged.
## D5 (2026-12-18, after the phase-1 primary numbers were visible): faster shuffle null, mathematically identical
The 200-rep training-label shuffle null took about 21 min per subject (each rep refitted a 6,144-feature ridge). It now uses an exact algebraic shortcut: shuffled targets are concept-level, so X'Y_shuffled = (X'M) Y_concepts[perm], and test predictions are a fixed matrix times Y_concepts[perm]. Checked on sub-02 HAND32: all 200 null values are identical to the original implementation (same seed). Speed only; same reps, same seeds, same α. The phase-1 primary numbers (UBM* below HAND32 in both halves) were already visible when this change was made. Because the change is exact, it can't move any number.
