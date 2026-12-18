# X1 EEG-to-fMRI prediction

Pre-registered test for the project owner's non-commercial UBM project. It asks whether a frozen UBM-small EEG embedding predicts moment-to-moment network BOLD in held-out people better than classic band-power features, in two public simultaneous EEG-fMRI datasets from different labs.

**Verdict is KILLED.** The primary test passed in both datasets (Δr +0.031 Rennes, +0.041 Penn State), but the pre-registered cardiac/gradient artifact check removed more than half the gain in Rennes. Start with `verdict.md`, then `docs/results.md`.

## Contents

- `verdict.md` is the one-paragraph verdict, and `dinner_version.md` is the plain-words version.
- `docs/preregistration.md`, `docs/premortem.md` and `docs/00_hashes.txt` are the plan, hashed at 2026-12-18 04:14:58 UTC before any real fit.
- `docs/deviations.md` has six logged deviations. Two are memory-only code changes, checked to give identical numbers. The rest are run exclusions under the pre-registered rules.
- `docs/results.md` is the write-up, `docs/results_tables.md` has the full tables, and `docs/next_round.md` has the call on another round.
- `results/` holds per-dataset model tables (CSV), full results (JSON), summary.json, extraction logs, the inventory and the Rennes timing check.
- `code/` holds the pipeline. `code/rerun.sh` reruns everything from scratch (venv, inventory, download and feature extraction, analysis, report). Expect about 7 to 8 hours on 4 CPU cores and about 10 GB of RAM. Run extraction and analysis one at a time, because running them together hit the container's memory limit.

## Data and limits

- **Data.** OpenNeuro ds002336, ds002338 and ds003768 (all CC0), with fMRIPrep derivatives from the openneuro-derivatives bucket. The raw downloads (about 50 GB) were deleted after use. The cached feature files (about 185 MB) stay on the session machine and are too big for the Drive connector, so they aren't here.
- **Limits.** CPU only, frozen encoder weights (CC BY-NC), $0 GPU. No person matching, no diagnosis, nothing published.
- **Blocked hosts.** openneuro.org itself, physionet.org, download.pytorch.org, zenodo.org, figshare, osf.io and api.dandiarchive.org were blocked. Nothing here needed them.
