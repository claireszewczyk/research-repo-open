# Deviations log

Each entry is written before looking at the affected result.

## Pre-hash design notes (not deviations; recorded for transparency)

- **sourcedata/ mismatch.** My first plan was to process each participant's continuous `sourcedata/` recording once and locate songs in it. That worked for sub-001, but for the other 19 the session files are not crops of that participant's sourcedata file (r ≈ 0.1). I switched to the official per-song session files before hashing. I did not try to find which sourcedata file belongs to whom, because that would be cross-participant person-matching.
- **GBM threading.** Multi-threaded LightGBM took 332 s per fit under CPU contention, against 6.7 s single-threaded. GBM is fixed at one thread with max_bin 63, written into the pre-registration before hashing.
- **Audio job restart.** The first audio-feature run was stopped by the 30-minute background limit and restarted with per-song caching. This is label-free, so it has no effect on any result.

## Post-hash execution notes (written before the affected results were looked at)

1. **T1 shuffled-label null run in chunks.** The first 4 × 100-rep null jobs were too slow under CPU contention (about 100-150 s per rep) and would have hit the 2-hour background limit without saving. They were stopped and rerun as 8 chunks × 25 reps per direction. Seeds are rep-indexed (1000 + rep), so the 200 reps are the same as one long run. No change to the protocol.
2. **Incomplete PERM sweeps for non-selected arms.** The background job running the PERM-base sweeps was stopped at the 2-hour limit after `perm_ubm_base_t4:lr`. `perm_ubm_base_t4:gbm` and `perm_ubm_base_mean+handz:{lr,gbm}` are rerun afterwards for completeness. They don't enter any primary test: the selected arm in both directions is `ubmz_base_mean:gbm`, whose PERM twin finished before selection.
3. **Embedding-queue duplication.** Two embedding queues briefly computed the same PERM-base participants (atomic writes, identical deterministic output). No effect.
4. **Onset-ERP pre-flight was ambiguous** (post-onset amplitude about 1.8× baseline, but the sign wasn't consistent across participants). Onset alignment rests on sub-001's exact crop and on all 240 files having length − WAV duration of 10.03-10.06 s. Recorded as a residual risk.
