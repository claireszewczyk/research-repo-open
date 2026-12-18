# W6 music-listening matching

Wave 6, direction 3 (tasks where handcrafted baselines are weak). One pre-registered test of Meta's Universal Brain Model (frozen encoder, CC BY-NC weights, CPU only, $0 GPU).

**Verdict: NULL.** See verdict.md, and dinner_version.md for plain words.

**Question:** from a few seconds of EEG recorded while people listened to whole songs, can frozen UBM embeddings tell which song was playing (T1), and which moment of a never-seen song (T2), better than handcrafted and envelope-tracking decoders, for listeners the model never saw?

**Data:**
- MUSIN-G, OpenNeuro ds003774 (CC0, via the S3 bucket): 20 participants × 12 songs, audio included.
- Exploratory second set: ds002721 (Daly; CC BY 4.0 per its README; probably in UBM's self-supervised pretraining corpus, so contamination-flagged).
- Audio model: MIT/ast-finetuned-audioset-10-10-0.4593 (BSD-3-Clause), encoder only.

**Answer:**
- No. Every pipeline was at chance for T1 (0.06-0.10 balanced accuracy, chance 0.083) and T2 (rank accuracy 0.49-0.52, chance 0.50).
- The pre-selected UBM arm beat the best handcrafted arm by +0.011 / +0.016 (margin 0.02, not significant) and its scrambled-weight copy by +0.004 / +0.006.
- 0 of 9 primary tests passed after Holm.

## Folder map

- `docs/preregistration.md`: the hashed plan (`docs/00_hashes.txt` holds its SHA-256, written before any label-dependent fit, with the code hashes)
- `docs/premortem.md`: sceptic and artifact-engineer requirements, boring twins, ranked failure reasons
- `docs/deviations.md`: pre-hash design notes and post-hash execution notes
- `docs/results.md`: all results, the kill-test table and weird things ranked by danger
- `results/`
  - `summary.md` and `summary.json`: everything, with Holm
  - `t1_sweep_*.json` (33 pipelines × 2 halves, per participant), `t1_primary.json`, `t1_null_*.json` (2 × 200 reps), `t1_kills.json`, `t1_full_*.json`
  - `t2_main.json`, `t2_null_0_200.json`
  - `ds2_results.json`, `power_sim.txt`, `preflight_onset_erp.txt`
- `code/`: `rerun.sh` reruns everything end to end. Modules: `w6lib.py` (HAND/UBM/PERM helpers, adapted from the W4/W5 common.py), `w6data.py` (loading, backward-TRF decoder, folds), `prep.py`, `audio.py`, `embed.py`, `t1.py`, `t2.py`, `kills.py`, `ds2.py`, `summarise.py`, `power.py`, `preflight_erp.py`, plus the diagnostic scripts used in pre-flight.

## Left out of Drive (size or binary)

- The raw EEG (about 17 GB) and the derived caches: processor windows, UBM embeddings, audio features (about 3 GB). These are regenerable with `code/rerun.sh`.
- The out-of-fold prediction arrays (`t1_full_pred_*.npy`, binary).
- The song audio. It's commercial music shipped inside the CC0 dataset, and only features were computed from it.

## Notes for the project

- **New dataset trap for known_bad:** in ds003774, `sourcedata/` continuous files match the session files only for sub-001. For the other 19 they don't, and they weren't cross-matched (person-matching rule). Use the per-song session files; the song starts 10.0 s into each.
- No blocked host was needed. ds002721's audio lives on an external university host, which I didn't attempt, so its T2 wasn't run.
- No registration forms were involved, so there's no by-hand list.
- **Another round?** No, not in this form (see verdict.md). This direction produced no hits, so there's no pivot.
