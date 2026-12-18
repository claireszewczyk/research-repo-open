# P-A MEG side: does frozen UBM-MEG add to strong handcrafted MEG features?

Part of "UBM discovery round 2 parallel". This is the first test of the MEG side of Meta's Universal Brain Model (universal-brain 0.1.1). The ~43 earlier tests used only the EEG side.

**Verdict: NULL** (see verdict.md, docs/05_results.md). Faces vs scrambled (ds000117): Δ = −0.002. Shape oddball (ds006012): Δ = +0.008, p = 0.075, below the preregistered bar. UBM beats PERM (scrambled weights) by +0.03 on both. **Another round: no** for the primary question. A 1-day check of the D2 per-time-token hint on a randomised-sequence MEG dataset is optional.

## Layout
- `verdict.md`: one-paragraph verdict. `dinner_version.md`: plain-language version.
- `docs/00_hashes.txt`: SHA-256 of the preregistration and code, frozen before any classifier was fitted (also uploaded to Drive at 21:22 UTC on 17 Dec, before results).
- `docs/01_api_notes.md`: Step 0, how universal_brain exposes MEG (sizes, sensors, 200 Hz, positions, token layout, pretraining overlap).
- `docs/02_skeptic_twins_premortem.md`, `docs/03_preregistration.md`, `docs/04_deviations.md` (10 entries, each logged before the results it could affect), `docs/05_results.md`.
- `results/`: per-dataset arm tables (`*_arms.csv`), full summaries (`*_summary.json`, including per-subject deltas, null, kills and secondaries), `verdict_mechanical.json`, `plan.csv` (trial selection), and the extraction log.
- `code/`: `rerun_all.sh` is the one-command rerun. The pipeline is plan.py → run_extract_all.py / extract.py (one fresh process per MEG file, atomic writes, resumable) → analyze.py → verdict.py.

## Data and licences
- ds000117 (Wakeman & Henson, CC0) and ds006012 (Sablé-Meyer et al., CC0), from the OpenNeuro S3 bucket. Raw files were deleted after feature extraction. Derived features (not raw data) were kept locally and are not uploaded, because of size.
- UBM weights are CC BY-NC 4.0 (non-commercial research only; cite Banville et al. 2026). The weights are not redistributed. The code is MIT.
- Only stimulus-category decoding of de-identified public data. No diagnosis, no individual identification.

## Blocked or manual items
None needed for this test. The brief's suggested hosts weren't required; everything came from OpenNeuro S3, PyPI and Hugging Face. Rejected datasets are listed in docs/03.
