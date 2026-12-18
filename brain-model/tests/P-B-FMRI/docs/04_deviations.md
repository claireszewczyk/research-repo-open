# Deviations log (each entry written before seeing the results it could affect)

## D1 (logged 2026-12-17 ~20:20 UTC, after a 1-subject pipeline smoke test, before any decoding)
**K4 position features drop `run_len`.** The preregistration listed window index, start time and run length. Each task is its own run with a fixed length (PIOP2 sub-0002: rest 480 s, WM 320 s, stop-signal 446 s, emomatching 270 s), so run length *is* the label. A position-only decoder would score ~1.0 trivially, and K4 would fire for a reason unrelated to BOLD. Window index and start time are kept. By design they have the same distribution in every class (windows 0–7 at the same times in every run), which is the timing confound K4 is meant to test. run_len stays in the metadata.

## D2 (same time) Smoke-test subject
The first eligible PIOP2 subject is sub-0002, not sub-0001: sub-0001 has no emomatching run, so the inventory excludes it. This isn't an exclusion under the integrity rule; it was never eligible.

## D3 (same time) Pooled readout skips masked tokens
UBM marks spatial patches that read only zeros as invalid and zeroes their tokens. The pooled and time readouts average only over non-zero (valid) tokens. With subcortex sampled from the volume, all 407 patches are normally valid. Token order was checked to be space-major (407 spatial × 10 time).

## D4 (logged ~21:05 UTC, after a code smoke test on 7 subjects with *scrambled labels*, before any real decoding)
- **Reading of the K2c/K3/K4/K-all baselines.** "Δ vs HAND+X" is implemented as (UBM+HAND+X) − (HAND+X): both sides get the nuisance features, so the test asks whether UBM still adds once the nuisance is available. Same classifier and normalisation as the primary.
- **Shuffled-label null hyperparameters.** Each rep reuses the per-fold hyperparameters chosen on real labels for the two primary arms, as preregistered ("fixed to those chosen on real labels").
- **UBM-time readout** uses LR with C = 0.1 fixed (no inner tuning), with HANDz under the same setting as its comparator. The preregistration said "LR" without the grid; fixing C was chosen for CPU time.
- **Code guard**: in S2, N is capped at the number of available training subjects. This only mattered in the 7-subject smoke test.
- The smoke test scrambled all labels at load time (`--quick`), so no real result was seen. Its outputs were moved to cache/ and aren't reported.

## D5 (logged 21:21 UTC, before any real decoding)
The container restarted mid-extraction (after 30 PIOP2 subjects). Extraction resumed from the per-subject checkpoints; the half-downloaded sub-0033 files are re-checked against the S3 listing sizes before use. Nothing else changed.

## D6 (logged 23:23 UTC, AFTER seeing the D1/PIOP2 results, BEFORE any D2/PIOP1 decoding; D2 extraction still running)
**Added kill test K6, "temporal schedule" boring twin.** The preregistered HAND summarises each window by its mean and SD (plus connectivity), so it has no time-resolved information. UBM's input has 20 time samples. Event timing is locked to run start, and windows sit at fixed run positions, so each task's evoked BOLD time course within a window is a strong fingerprint that a simple time-resolved baseline could also read. I didn't name this twin in the preregistration; I'm adding it now.
- **HAND-ts** = HAND + the 20-region time series of the window (20 regions × 10 TRs, flattened, 200 features; region_ts was already saved). Same normalisation and classifier family as best HAND (inner-tuned). **TS-only** = region time series alone.
- **K6**: Δ6 = BA(UBM+HAND-ts) − BA(HAND-ts), per subject, one-sided sign-flip. If Δ6 ≤ 0 or p ≥ 0.05, K6 fires (the gain is explained by a time-resolved handcrafted baseline).
- **Status**: binding for D2 (registered before any D2 decoding). For D1 it is **post-hoc** and reported as such, but I'll apply the same rule to D1 in the verdict, following lessons_v3 §10 (a twin that explains the gain overrides the mechanical call).
- The UBM time-token readout (UBMt) is also compared against HAND-ts in the same way, as a secondary.

## D7 (logged at write-up, after all results)
- The tangent-space step failed on the first real D1 run because joblib passes large arrays as memmaps. Fixed by converting to plain arrays (no change to the method). That failed run produced no results.
- holm.json is computed by report.py from the two per-dataset sign-flip p-values (the analysis script writes it only when both datasets run in one call; they were run separately).
- No other changes. Verdict rules applied as written; K6 applied to both datasets.
