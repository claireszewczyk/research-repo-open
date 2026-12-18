# Deviations from the pre-registration

Each item is logged with the time it was decided. All were decided **before any embedding, probe or AUC was computed on real data**.

1. **Mouse window sampling seed (decided during the build, before analysis).** The pre-registration said "seed 0" with one global random stream. Building one mouse at a time took ~100 s per mouse (2.5 h serially), so the mouse build was split into 3 parallel shards. Each mouse's window sample is now drawn with its own seed (its subject number), so the result doesn't depend on shard order. The window rules (pure 8-s windows, transition guard, cap of 200 per class per mouse) are unchanged.
2. **Time-warp windows are sampled once per mouse** (the first draft re-sampled them per run). This is a bug fix, made before the build that produced any output.
3. **Stage-key check passed narrowly.** NREM precedes 80.3% of REM entries (the rule needed ≥ 80%). The denominator counts all entries into REM, including from code 4 (likely artifact/unscored). The decoded key (1 = W, 2 = NREM, 3 = REM, 4 dropped) is the conventional one. This isn't a deviation, but it's flagged because it passed by 0.3 points.
4. **Download host.** openneuro.org itself is blocked in this environment. All OpenNeuro files came from the dataset's official public S3 bucket (s3.amazonaws.com/openneuro.org), which serves the same files. No blocked host was used.
5. **Rat build made resumable (bug fix, before any analysis).** A truncated download of sub-06 crashed the first rat pass. Downloads are now size-checked against S3 and retried, and each rat is saved separately. Per-rat sampling seed = rat number (as for mice). sub-01 to sub-05 are re-processed with the new code, so all rats are handled identically.
6. **Phantom channel.** The phantom recordings have no channel named `Fp1`. The pre-registered fallback (first EEG channel, `A1`) was used. Each phantom condition is only ~5 minutes long, giving 39–41 windows per condition instead of up to 300.
7. **Out-of-memory restarts.** Three parallel mouse shards (plus the human embedding job) exceeded the 16 GB limit twice. The build was restarted as two shards over the same per-mouse files. Finished mice are skipped, and any half-written file is checked and rebuilt. Because each mouse has its own seed, results don't depend on which worker built it.
8. **Session worker restart (out of memory).** Two parallel mouse workers plus a shell command exceeded memory and the session's worker was restarted. The remaining mice are built by **one** worker. Files are now written atomically (temp file, then rename), and every existing part was reloaded and checked before continuing. No analysis had run.
9. **Null refits run in 3 parallel processes** (joblib), with the same 200 within-subject permutations drawn in order from seed 0. Speed only, same result.
10. **One process per mouse.** Memory grew inside a long-lived build process until it was killed at mouse 66, so each mouse is now built in a fresh process (`code/build_mice.sh`). Same rules and seeds.
11. **Embeddings cached ahead of the analysis** (`code/preembed.py`) while rats built. Compute only; the analysis loads the same cached arrays.
12. **Rat file names.** sub-06's session is labelled `task-test`, not `task-rest`. The file name is now read from the downloaded header instead of assumed. The earlier "truncated download" was in fact this 404.

## Round 3 (position audit) deviations

R3-1. **C selection.** The round 3 pre-registration says "C by inner GroupKFold". To fit the night, C is chosen by GroupKFold(3) over mice on a fixed 12,000-window random subsample (seed 0) from {0.01, 0.1, 1, 10}. Each leave-one-lab-out fold is then fit on its full training set. Decided before any round 3 probe was fit.
R3-2. **Mouse labs as the held-out unit.** Leave-one-lab-out folds use the `lab` column built in round 2, as pre-registered.
