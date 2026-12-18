# P-B fMRI side: does frozen UBM's fMRI encoder help decode task state?

Part of UBM discovery round 2 (parallel test P-B). It's the first test of the Universal Brain Model's **fMRI** path; the 43 earlier tests used only EEG.

**Verdict: STRONG**, with caveats. See `verdict.md`, and `dinner_version.md` for the plain-language version.

## What was tested

Which of 4 tasks a held-out person is doing, from 20 s of BOLD. Two CC0 OpenNeuro datasets, using their fMRIPrep derivatives from the openneuro.org S3 bucket:

- D1 AOMIC-PIOP2 `ds002790`: rest / working memory / stop-signal / emotion matching
- D2 AOMIC-PIOP1 `ds002785`: anticipation / emotion matching / gender-Stroop / working memory

36 subjects each and 1,152 windows each. Arms: handcrafted (HAND, HANDz), frozen UBM-small, permuted-weight UBM (PERM), and their combinations, each with logistic regression and a tuned GBM.

## Headline

| | D1 | D2 |
|---|---|---|
| Best HAND | 0.582 | 0.635 |
| UBM + HAND | 0.712 | 0.725 |
| PERM + HAND | 0.597 | 0.641 |
| Δ, Holm p | +0.129, 0.0002 | +0.090, 0.0002 |

No kill test fired: motion, global signal, position, a few subjects, or a time-resolved handcrafted baseline. Full numbers are in `docs/05_results.md`.

## Layout

- `docs/00_hashes.txt`: SHA-256 of the preregistration documents, hashed at 20:04 UTC on 17 Dec before any task data was downloaded. Also on Drive from 20:33 UTC. The added kill test K6 was hashed and uploaded at 23:23 UTC, before the second dataset was analysed.
- `docs/01_api_notes.md`: Step 0. How `universal_brain` takes fMRI (fsLR 91k CIFTI, 1 Hz, +5 s, detrend+z), CPU costs, and the TemplateFlow hash breakage and its fix.
- `docs/02_skeptic_twins_premortem.md`, `docs/03_preregistration.md`, `docs/04_deviations.md` (D1 to D7), `docs/05_results.md`, `docs/05_results_tables.md`.
- `results/`: per-dataset JSONs (all arms, per-subject scores, chosen hyperparameters, null, kill and secondary tests), `k6_*.json`, `cross_dataset.json`, `holm.json`, extraction logs, `inventory.json` (S3 file list and sizes), `templateflow_versions.txt`.
- `code/rerun.sh`: one script that reruns everything (venv, template files, inventory, extraction, analysis, report). About 6 to 8 h on 4 CPUs / 16 GB. The steps are `inventory.py`, `pipeline.py` (per-subject, resumable), `analysis.py`, `analysis_k6.py` and `report.py`.
- `P-B_fMRI_side.zip`: everything above.

## Things you may want to act on (not done; each needs your yes)

1. **Upstream bug report.** universal-brain 0.1.1 pins SHA-256s for TemplateFlow fsLR files, which TemplateFlow republished on 11 Dec 2026. Building the fMRI encoder now fails on a fresh install. I worked around it by fetching the older S3 object versions that match the pins (the same host, verified by hash). It's worth an issue on facebookresearch/universal-brain.
2. **The next round** (`verdict.md`): a parcel-level time-resolved HAND, a within-run design that isn't at ceiling, a second lab with native CIFTI, and the base encoder.

## Rules followed

Public CC0 de-identified data only; task-condition decoding only (no diagnosis, traits or re-identification). The weights are CC BY-NC 4.0 (non-commercial research; cite Banville et al. 2026; weights not redistributed). CPU only. No hosts were worked around: the openneuro-derivatives bucket, which has its own endpoint, wasn't used. Nothing was posted or submitted anywhere except this Drive folder.
