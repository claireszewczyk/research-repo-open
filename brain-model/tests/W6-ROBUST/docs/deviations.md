# Deviations log

Each entry is logged before looking at the results it affects.

## Before the hash (already disclosed in preregistration.md, listed here for completeness)

- One 8-s UBM window per 30-s epoch instead of W5's two averaged windows, for compute.
- 48 epochs per night instead of W5's 96 run epochs, for compute (44 nights × 35 conditions). The epochs are evenly spaced and label-free.
- `lib.sleep_expert`: +1e-9 inside the spindle-envelope log ratio, plus a final finite clip in `hand_sleep`, so a zeroed channel gives finite features. Real channels are unchanged.
- The processor's notch list depends on input rate: at 200 Hz input it notches 50/60 Hz, and at 256 Hz it adds 100/120. Everything is resampled to 200 Hz before damage, so the processor notches 50/60 Hz. The 50 Hz line-noise damage is therefore removed by both the processor and HAND's notch (boring twin T2).

## After the hash
- 2026-12-17, during the build, before any analysis: the container restarted and killed the build after 146 of 1540 condition files. No files were half-written, since saves are atomic. The build was restarted with the same job list and resumes at the first missing condition, so results are unaffected.
- 2026-12-18 00:18 UTC, before any analysis: the container restarted a second time (HMC 550/840 files, ZAN 0). To get the pre-registered primary finished soonest under repeated restarts, the build now runs in two phases. Phase 1 builds the 27 MAIN conditions for every night; phase 2 builds the 8 secondary conditions. The design and code paths are unchanged (`build.py` takes an optional phase argument). If phase 2 doesn't finish, the secondary robust-trick results will be marked missing.

## Deviation (02:17–03:18 UTC, before any results were read)
- I started `analyze.py HMC` early, believing HMC's primary conditions were complete. They weren't: night SN021 was still missing 4 conditions, so the run would have covered 23 of the 24 nights. It also slowed the build by competing for the 4 CPUs. I killed it after 60 min, and I haven't read the partial arm_summary.csv it wrote. Both labs get a fresh analysis once every primary file exists (checked by a script, not by eye).

## Deviation (05:20 UTC, before any results were read)
- The build stalled with no CPU use. The kernel's out-of-memory killer had stopped 17 build processes (each can reach ~3.8 GB, and the container has 15 GB), so 7 nights were left incomplete. Neither xargs nor the pipes failed visibly. I restarted the build with 3 parallel jobs instead of 4. It resumes: finished files are skipped. Data, conditions and analysis are unchanged.

## Deviation (07:35 UTC, before any results were read)
- The two lab analyses ran in parallel for 2 h without either reaching its first output. Likely cause: two LightGBM processes, each with 4 OpenMP threads, competing for 4 CPUs. (Alone, HMC reached its first output in 15 min.) I killed both. LightGBM's `n_jobs` is now set by the environment (`LGBM_JOBS`, default 4, unchanged), and the analyses were relaunched with 2 threads each. This changes compute only. Probes, hyperparameters, seeds and statistics are unchanged.
- The secondary build (robust tricks, white noise) stays paused until the primary analysis is finished.

## Deviation (08:30 UTC, after the primary results were read)
- The secondary conditions (white noise 0 dB; median filter on clean, pink −5, art 4, line −20; re-referencing on clean, art 4, wander −5) were only partly built: 89 of 192 HMC files and none for ds007181. Restarts, out-of-memory kills and thread contention cost about 5 hours of compute. I stopped the secondary build rather than rerun the full analysis to add them. The robust-tricks and white-noise secondary analyses are **not reported**. The trained-on-corrupted secondary analysis is reported, because it only needs primary conditions. None of this touches the primary analysis or the verdict.
