# Deviations log

Every entry below was written before the affected result was seen, unless the entry says otherwise.

## D1 (design, written at pre-registration) Holm over two older-adult datasets, not over age groups
The brief says to Holm-correct "across the age groups you run". Only the older-adult group could be run, because the infant arm is BLOCKED. I found two independent within-lab older-adult datasets (ds007181 and ds005555), and each is analysed separately, as the "within one dataset at a time" rule requires. Holm is applied over these two primary tests (m = 2). This is the same or more conservative than one test.

## D2 (design, written at pre-registration) The young-adult reference is 32 of the 64 young BOAS people
This was done to fit compute: about 2 min per recording on 4 CPUs. The 32 were drawn at random with seed 7, one night each. A size-matched check (12-person subsamples) is included in S1.

## D3 (design, written at pre-registration) HAND high-pass at 0.3 Hz instead of home-turf's 0.5 Hz
The point is to keep slow-oscillation content (0.5-2 Hz), which the sleep-expert block measures. The UBM processor is unchanged.

## D4 (execution, 2026-12-17 ~05:16 UTC, no results seen) Two build workers with 2 torch threads each
Build throughput was improved by running two per-recording workers with NTHREADS=2 instead of one worker with 4. Lock files keep them from both building the same recording.
- The pilot recording (ds005555 sub-12) and the first two built after it (sub-17, sub-19) used 4 threads.
- Thread count can change float results at about the 1e-6 level. It has no effect on the design.

## D5 (execution, ~05:20 UTC, no results seen) analyze.py edited after its hash was taken
- `warnings.filterwarnings("ignore")` was added.
- A bug was fixed where `--dry --part null` wrote synthetic cells to results/cells. Those files were deleted before any real fit.
- The pre-registered S1 size-matched young-subsample analysis (`--part young_sub`, 20 × 12-person subsamples, 6 folds) was implemented. It had been described in preregistration.md but not yet coded.
- summarize.py was written after the hash. It only reads cached cells and applies the pre-registered rules.
- The hashes of the code as executed are appended to docs/00_hashes.txt.

## D6 (execution, ~05:25 UTC, no results seen) Memory-safe loading; ds007181 resampled to 256 Hz before processing
ds007181 nights (1024 Hz, 24 channels, about 5.6 GB as float64) crashed the build through out-of-memory. The loader now picks only the channels it uses before loading.
- ds005555: this changes nothing numerically.
- ds007181: the 9 used channels are also resampled 1024 → 256 Hz with MNE's anti-aliased resampling before HAND and UBM preprocessing. That is the same rate BOAS ships at. HAND and the UBM processor both resample to 200 Hz afterwards anyway.
- No ds007181 recording had been built before this change, so all ds007181 recordings use the same path.

## D7 (execution, ~07:05 UTC) Analysis parallelised; the run was paused while builds finish
With two build workers competing for 4 CPUs, one analysis cell (OLD-Z stage5 HAND, κ = 0.600, which is the only score seen so far) took 462 s, and the full plan would not finish. I stopped the analysis (cells are cached), let the builds finish, and parallelised the independent cells and the null repetitions with joblib (NJOBS = 4).
- This is a compute change only. The folds, seeds, C grid, permutation draws and statistics are unchanged. Null permutations are now drawn up front in the same RNG order.

## D8 (execution, ~08:10 UTC, OLD-B not yet analysed) BOAS nights with EOGL/EOGR
Ten older BOAS nights (sub-109 to sub-117 and sub-121, which are pids 96-98 and 100) have `PSG_EOGL` and `PSG_EOGR` instead of `PSG_EOG`, so their build failed. For those nights, EOGL is used as the single EOG channel. This keeps the EXG feature set the same size within ds005555. It affects only the EXG arms (K3), not HAND or UBM. No OLD-B result had been computed.

## D9 (execution, ~09:35 UTC; reference deltas had been seen) Young-subsample loop made resume-safe and parallel
The S1 size-matched loop re-seeded its RNG on resume, which would have given different person draws after a restart. It now draws all 20 subsamples up front from the same seed (21), in the same order. The 3 reps already computed are therefore unchanged, and the rest run in parallel. The analysis is otherwise unchanged.

## D10 (after results, ~09:45 UTC) Exploratory analyses added after seeing the primary results. Not pre-registered; labelled exploratory everywhere.
1. Per-stage F1 for B+HANDz vs HANDz in every group (`results/exploratory_per_stage.txt`).
2. An N3-by-person breakdown in OLD-B. It showed that 124 of OLD-B's 154 sampled N3 epochs come from 2 of 12 people. For those two, per-night z-scoring (HANDz) lowered N3 recall from 1.00 under raw HAND to 0.43 and 0.66.
3. A boring-twin baseline that pools raw HAND and HANDz (HAND+HANDz), checked against B+HAND+HANDz in all four groups (`code/exploratory.py`, `results/exploratory_hand_plus_handz.json`).

None of these changes the pre-registered verdict rule. They are reported to explain where the gain sits.

## D11 (after primary results, before any UBMz result, ~10:30 UTC) Exploratory UBMz arm, at the parent session's request
At the parent session's request, based on the W4 label-efficiency finding (UBMz +0.049 there, post hoc), I added exploratory arms that z-score the UBM embedding per recording.
- The arms are UBMz+HANDz and B-PERMz+HANDz (the PERM twin), each against HANDz. For context I also added UBMz+HAND+HANDz against HAND+HANDz. Stage5 only, in all four groups.
- One caveat to note in advance. Embeddings exist only for the class-capped sample of each night, so UBMz is z-scored over that sample, not over all epochs as HANDz is. The per-night mean therefore depends a little on which stages a night has, which could leak label information. The PERMz twin carries the same leak, so it controls for it.
- This is logged before any UBMz score was computed. It isn't pre-registered and doesn't change the verdict rule.
