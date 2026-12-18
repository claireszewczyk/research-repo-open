# W5 trained head cross-lab sleep

**Part of:** UBM discovery round 2 (parallel).

**Question:** does a small trained readout over frozen UBM-base token sequences help cross-lab sleep staging beyond tuned GBM-HAND? The readout is attention pooling plus a linear layer, with or without a gradient-reversal lab adversary. The test is leave-one-lab-out over W3's four labs: BOAS ds005555, HMC, ZAN ds007181 and Surrey ds005207.

**Verdict: NULL.** See `verdict.md`, `dinner_version.md` and `docs/results.md`.

| | |
|---|---|
| Primary Δκ (S-UBMadv − GBM-HAND) | −0.042 [−0.074, −0.010], loses in all 4 labs |
| Cause (post-hoc) | mostly the preregistered balanced-class stacker. Fair combiners give +0.000 [−0.023, +0.024] |
| UBM vs PERM, head alone | 0.506 vs 0.393 κ. HAND-MLP alone scores 0.607 |
| Adversary | inert. Lab ID is 0.878 without it and 0.877 with it |
| Label null | passes, p = 0.0099 (100 reps) |

## Layout
- `docs/preregistration.md`: design, grids, thresholds and predictions, written before any data was built. Its SHA-256 and timestamp are in `docs/00_hashes.txt` (11:49 UTC 2026-12-17). Code and output hashes are added there at each later step.
- `docs/premortem.md`: skeptic's demands, boring twins and kill tests.
- `docs/deviations.md`: D1–D5, each logged before the results it could affect. The exception is D5, the post-hoc stacker diagnostics, which is marked as post-hoc.
- `docs/results.md`: every number, nulls first, with predictions vs outcomes.
- `results/`:
  - `summary.json`: all preregistered statistics.
  - `posthoc_stacker.json`: exploratory.
  - `oof_predictions.npz`: out-of-lab predictions for every arm.
  - `null_deltas.npy`
  - logs, night list (`units.json`) and S3 listings.
  - Per-fit checkpoints (`results/fits/`, 62 MB) are left out of the zip for size. Rerunning recreates them.

**Drive copy:** the Drive connector takes file contents only as inline text, so Drive holds the text files (README, verdict, dinner version, all docs, the result JSONs, `units.json`, `build_log.txt` and all code). The zip (`W5_trained_head_cross_lab_sleep.zip`, 0.74 MB), `oof_predictions.npz`, `null_deltas.npy`, the full `analyze_log.txt` and the three S3 listings (copies of W3's) were not uploaded. Every file's SHA-256 at the time of writing is in `docs/00_hashes.txt`.
- `code/`:
  - `rerun_all.sh`: the one rerun script, end to end.
  - `build.py` and `run_build.py`: per-night HAND features, UBM-base and PERM-base token sequences, using W3's loaders, harmonisation and 35 Hz low-pass.
  - `analyze.py`: all fits and stats. Every fit is checkpointed and resumable.
  - `posthoc.py`
  - `w3lib.py` and `s3list.py`: unchanged from W3.

## Rerun
`bash code/rerun_all.sh` runs on 4 CPUs and 16 GB with no GPU. The build takes about 2.2 h with 3 workers and the analysis about 4.7 h. Raw EDFs are deleted after each night is cached. The token cache is about 9 GB.

## Compute actually used
- CPU only, $0 GPU.
- Feature build: 11:52–14:11 UTC, 330 nights, 1 failure (ZAN sub-51, truncated EDF, also excluded in W3).
- Analysis: 14:12–18:57 UTC.

## Rules check
- **Data:** public, consented, de-identified data only, from OpenNeuro via S3 and HMC via Hugging Face.
- **Claims:** no re-identification attempts. The lab-ID probe identifies the recording lab, not a person. No diagnostic claims.
- **Licence:** the UBM weights are CC BY-NC, used for non-commercial research only.
- **Blocked hosts:** none were worked around, and no registration forms were filled in.
- **Needs doing by hand:** nothing. No blocked host or form was needed for this run.
