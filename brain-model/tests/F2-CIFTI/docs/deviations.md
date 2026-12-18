# Deviations log (each entry written before seeing any result it could affect)

## D1 (2026-12-18 ~01:30 UTC, before the first smoke test, before any decoding)
**Valid window range uses the 1 Hz grid length.** The preregistration gives the valid start range as [10, dur − 25] s with dur = T·TR. The 1 Hz grid built by np.interp (UBM's resampler) ends at the last sample, (T−1)·TR, so it holds (T−1)·TR + 1 samples, not T·TR. A window near the end would therefore be cut short. I now use dur1 = (T−1)·TR + 1 and the range [10, dur1 − 26] (1 s margin for rounding the start to whole seconds). The same rule applies to T2 blocks (a block is kept if round(onset + 5) + 14 ≤ dur1). This is label-free and applies to every run identically.

## D2 (2026-12-18 ~02:05 UTC, after the code smoke test on 6 subjects, before any real primary decoding)
- The `--quick` smoke test scrambled the task labels but **not the `run` column**, so the S5 run-identity diagnostic was computed on real run labels for the 6 extracted ds000009 subjects. I saw that output: stop-signal run-1 vs run-2, HANDz 0.48, PTSz 0.50, UBMz 0.65, PERMz 0.52, n = 6. No primary, kill or other secondary result on real labels was seen (all those were on scrambled labels, near 0.25). Fixed: `--quick` now scrambles `run` too. S5 will be reported as preregistered. I note here that I saw this tiny-n preview before it.
- Implementation detail, no change of method: the PCA inside the PTS pipeline is capped at (training rows − 1) for the tiny few-label folds (N = 2 subjects can have fewer rows than 64).
- The smoke-test output was moved to cache/quick/ and is not reported.

## D3 (2026-12-18 ~02:48 UTC (time first mis-typed as 03:55 in the 02:51 Drive copy), during the first real D3 run, after seeing the single-family LR scores only)
**Added a full-feature parcel time-series baseline (PTSF) because the PCA version was near chance.** In the first real D3 run, the preregistered PTS (PCA 64/256 → LR) scored 0.315 (raw) and 0.313 (z). By then I had also seen HAND|LR 0.566, HANDz|LR 0.578, HAND+PTS|LR 0.559, HANDz+PTSz|LR 0.573, UBM|LR 0.556, UBMz|LR 0.621, PERM|LR 0.280 and PERMz|LR 0.292. **No UBM⊕baseline combination and no Δ had been computed.** I stopped the run.
- Why: PTS contains the window means that HAND uses, so it should score at least about as well as HAND. PCA on the raw parcel × time matrix keeps the high-variance temporal fluctuations and evidently discards the low-variance discriminative pattern. A PTS baseline at 0.31 isn't the strong comparator the preregistration intended.
- Change: two families added to the best-HAND candidate set. **PTSF** is the 379 × 10 parcel time series fed to StandardScaler + LR with no PCA, C tuned over the same grid. **HAND+PTSF** is HAND concatenated with PTSF. Both come in raw and z versions. They are LR only: GBM on 3,790 raw time points was not preregistered and is expensive. If a PTSF family is best, the other-classifier check uses the matching PCA family with GBM. K6's base is the best of HAND+PTS (LR/GBM) and HAND+PTSF (LR).
- Direction: this only adds candidates to best-HAND, so it can only make the primary and K6 harder for UBM. Everything else is unchanged. The original PCA families stay in and are reported.
- Applies to all three datasets (D4 and D5 have not been analysed at all).

## D4 (logged at write-up, after all results)
- **UBM-base was run on D3 only.** The preregistration said "D3 first, then D5 if time allows". I didn't run D5-base, because extraction took about 8 h in total and the D5 primary was already null.
- **Window jitter does not remove position information when run lengths differ.** It is preregistered and reported, not changed. Because the valid start range runs to each run's end, start times track run length. Position-only decoders scored 0.61 (D3) and 0.91 (D4; spatialdetection runs are 270 s, the other runs 340–500 s). K4 (position given to the baseline) is the preregistered guard and was applied as written. It did not fire, though in D4 it shrank Δ from +0.078 to +0.036.
- report.py marks kill tests only for datasets that pass the primary, as the preregistration says. In D5, which failed the primary, several kill conditions were also met. They are shown in the table for completeness but have no bearing on the call.
- The orchestration script (code/orchestrate.sh) only sequences the steps. No method change.
