# Deviations from the preregistration

Each entry was logged before looking at any result it affects.

## D1 (2026-12-17 ~23:02 UTC; before any real fit): LightGBM grid cut for compute
Pre-registered: both probes for every arm x N x 50 draws. Measured on this 4-CPU machine while the
feature builds run: one LightGBM fit with ~1,000 columns takes ~20 s, against ~0.1 s for LR. The full
LightGBM grid (16 arms x 4 N x 50 draws x 3 labs, about 9,600 fits) would take more than 50 hours.
Change:
- LR runs the full grid as pre-registered (all arms, 50 draws).
- The probe decision (prereg 6) is unchanged: HANDz at N = 3 on HMC, LR vs LGBM, 50 draws each.
- LGBM otherwise runs a reduced grid: arms HANDz, UBMz-b+HANDz, PERMz-b+HANDz, RPz+HANDz,
  HANDz+EXGz and UBMz-b+HANDz+EXGz; N 1, 3, 5, 10; 10 draws per N (draws 0-9 of the same seeded list,
  so they pair with LR).
- If LGBM wins the probe decision, the primary test runs on LGBM with these 10 draws per N, and the
  night-shuffle null drops to 50 reps x 3 draws per N (p floor 1/51 ~ 0.02, still below 0.05). That
  decision, and its result, are recorded as D2 before the primary is computed. (It ended up as D3, because D2 was taken by a file-format fix.)
  If LR wins, everything proceeds exactly as pre-registered.

## D2 (2026-12-17 23:15 UTC; before any fit): ds003574 sub-05 hypnogram is UTF-16
The build of sub-05 crashed because its hypnogram TSV is UTF-16 (BOM FF FE); all others are UTF-8.
The reader now detects the BOM. No rule changed. (Its row count still matched triggers - 1 in pre-flight,
because `wc -l` counts the 0x0A bytes of UTF-16 too.)
Observation (not a change), same time: sub-05's EEG file covers only 1,139 s although the run has 3,589
volumes (~7,500 s), so only 35 epochs exist for sub-05. That is a truncated upload. It passed the
pre-registered row-count rule, so it stays in, as pre-registered.

## D3 (2026-12-18 00:08 UTC; before the primary contrast is computed in any lab): primary probe = LGBM
Pre-registered probe decision (HANDz, N = 3, HMC, 50 draws): LR kappa 0.5006, LGBM 0.5067, so LGBM is
the primary probe (results/probe_decision.json). The margin is tiny (+0.006), so in practice the two probes
are tied for HANDz here. As set out in D1, the primary therefore runs on LGBM with 10 draws per N
(draws 0-9), and the night-shuffle null uses 50 reps x 3 draws per N. LR results (full grid, 50 draws)
are reported side by side as the pre-registered secondary probe (S4).
At this point the ds003574 LR curves file and the HMC LR curves were being computed, but no contrast had
been printed or read. The build logs and curve logs print only per-arm timings and mean kappa per N, and
I have not read the kappa lines.

## D4 (2026-12-18 01:15 UTC; before any ds003768 fit): three ds003768 subjects failed to build
- sub-16 task-sleep_run-1: the .vhdr/.vmrk are on S3 but the .eeg is not (404). That run is dropped;
  sub-16's other runs are built. (A failed run had skipped the subject's remaining runs; each run now fails alone.)
- sub-32: rows like "810 W" in the stage table (missing tab). Parsed as time 810, stage W.
- sub-28: transient network error (curl exit 56). Retried.
No rule changed.

## E1 (2026-12-18 02:20 UTC; POST HOC, exploratory, after seeing all primary results)
Seen in the results: in ds003768, per-RUN z (prereg 2-3: unit = run) collapses every z-scored arm to near
chance (LR HANDz kappa ~0.04 vs raw HAND ~0.29). The 10-min rest runs are almost all wake and the 15-min
sleep runs are short, so per-run statistics erase the run-level differences that carry stage information.
Exploratory only, not part of any test: the same LR curves with z computed per PERSON (all runs of one
subject pooled, still label-free) for HANDz, UBMz-b+HANDz and PERMz-b+HANDz, 20 draws per N. It is
reported as exploratory and does not change the verdict.

## Note on an interim look (2026-12-18 ~02:03 UTC)
I ran stats.py on HMC and ds003574 once while ds003768's analysis was still running. It showed HMC passing
and ds003574 not. Nothing about ds003768's analysis, the tests or the thresholds changed after that look.
The only later item is E1, which is post hoc and labelled as such.
