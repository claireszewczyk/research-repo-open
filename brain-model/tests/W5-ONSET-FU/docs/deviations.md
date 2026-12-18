# Deviations and clarifications

Each entry is dated and says whether it was logged before or after any real result was seen.

**D1 (2026-12-17 11:46 UTC, before results). Build started before the hash.** The per-night feature build (HAND + UBM tokens; labels used only to choose which epochs to cache, exactly as W4) was started at 11:44:50 UTC, about a minute before the preregistration was hashed (11:46) and uploaded to Drive (11:46:44). The build computes and caches features only. One Surrey plumbing night (sub-001) was built before that to test the loader (shapes, stage counts, first onset 11 s, timing). No model was fitted and no label-vs-feature number was computed before the hash.

**D2 (before results). W4's epoch selection keeps every W epoch.** W4's preregistration text says "all W (random 150 if more)", but W4's code (`build_night.py`, reused unchanged) caches every W and N1 epoch of the night; the 150 cap only sets the 5-stage sample and its weights. W4's own epoch counts (171 W per HMC night) confirm the code is what ran. This follow-up reuses the code, so every W epoch is in the wake-vs-N1 task, as in W4.

**D3 (before results). Two HMC build drivers.** To keep 4 cores busy, the Surrey and ds007181 build drivers each move on to HMC when they finish. `run_build.sh` was given a per-shard lock (`mkdir cache/hmc/shardNN.lock`) and a per-process download folder so the two drivers never build the same night. The script was replaced by `mv` (not edited in place) while the drivers were running, so the running shells were unaffected. This was done at about 11:45, just before the hash, so the hashed `run_build.sh` already contains it.

**D4 (before results). Analysis code written after the hash.** `code/analyze.py` (W4's file with the W5 changes marked) and `code/tables.py` were finished after the preregistration was hashed. They implement the preregistered tests. Before any real-label fit they were checked with a dry run in which the stages were shuffled within each night (`DRY=1`, outputs to a scratch folder). Their hashes before the first real fit are appended to `00_hashes.txt`.

**D5 (2026-12-17 17:36 UTC, after Surrey results, before ds007181 or HMC results). Surrey-only interim report.** When Surrey's arms and nulls finished, `analyze.py report` was run with `DSETS=ds005207` to look at Surrey alone (saved in `results/interim/`). Nothing in the tests, grids, thresholds or code was changed after this look. The final report was run on all three datasets with the hashed code.

**D6 (2026-12-17 21:36 UTC, operational, before ds007181 or HMC results). HMC arms started early.** HMC finished building before ds007181, leaving two cores idle. The HMC arms were started by hand with the same `analyze.py cv` commands and arm groups as `run_analysis.sh`, two processes at a time. `run_analysis.sh` skips arms and null reps whose files already exist, so the result is the same as running it in order. No code changed.

**D7 (2026-12-17 23:37 UTC, operational, before ds007181 or HMC results). HMC nulls started early.** With HMC's arms finished and three cores idle while the last ds007181 arm group ran, the HMC 200-rep nulls (A, then B) were started by hand in three rep ranges with the same `analyze.py null` command. Each rep is its own file with a fixed seed, so the reps are identical to those `run_analysis.sh` would make, and it skips reps that already exist.

**D8 (2026-12-18 01:06 UTC, operational). Container restart.** The machine restarted at about 01:05 UTC while the ds007181 family-B null was running (152 of 200 reps written). All cached features, arms and null reps survived on disk. The 48 missing reps (38-49, 88-99, 138-149, 188-199) were rerun with the same command and seeds. No code changed.
