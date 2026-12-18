# THREAD R3-12 broadband retest

Follow-up to R3-12 ("earthquake early warning", same Drive folder). Question: does UBM's M >= 3 magnitude gain from the first 3 s of a P wave survive when training and testing use broadband HH velocity only, with enough data, in two independent networks, against a HAND baseline that includes amplitude-ratio features?

**Verdict: NULL** by the pre-registered rule (docs/07_verdict.md). SC passes clearly (+0.094 at M >= 3); NC misses the 0.05 bar (+0.044, CI 0.031-0.055) and weakens in SNR-matched bins.

## Contents

- `docs/00_hashes.txt`: SHA-256 of the pre-registration (hashed 13:34:29 UTC, before any waveform download) and of the later docs.
- `docs/04_preregistration.md`: design, kill tests, predictions. Discloses that the hypothesis came from R3-12's results.
- `docs/year_selection.md`: metadata counts per year used to pick years.
- `docs/05_deviations.md`, `06_results.md`, `07_verdict.md`.
- `results/`: `main_tests.csv` (every pre-registered and secondary test with CI), `main_metrics.csv`, `main_strata.csv` (magnitude bins, distance terciles, SNR tertiles), `main_{NC,SC}_null.csv` (200 shuffled reps), `main_{NC,SC}_pred.csv` (CV predictions per trace), `main_transfer_pred.csv`, `main_summary.json`.
- `figures/`: `delta_mae_by_magnitude.png`, `gain_with_without_ratio_features.png`, `shuffled_null_M3.png`.
- `code/`: pipeline.

## Data

AI4EPS/quakeflow_nc waveform_h5/{2010,2011,2014,2021}.h5 and AI4EPS/quakeflow_sc waveform_h5/{2009,2011}.h5 on Hugging Face (MIT), 51.6 GB, streamed one at a time and deleted after windowing. Cite NCEDC (doi:10.7932/NCEDC), SCEDC (doi:10.7909/C3WD3xH1) and PhaseNet (Zhu & Beroza 2018). UBM weights (facebookresearch/universal-brain) are CC BY-NC 4.0: non-commercial research only, no operational early-warning claims.

## Exact commands (4 CPUs, 16 GB RAM, CPU only)

```bash
python3 -m venv DATA_DIR/ubenv
pip install torch universal-brain mne scikit-learn scipy pandas h5py huggingface_hub matplotlib
# year selection from metadata (events.csv, picks.csv of both datasets in the current folder)
python code/count_years.py
# download -> window (fresh process per year, python -I) -> delete -> embed (fresh process per year)
bash code/run_all.sh            # calls code/run_year.sh, code/extract.py, code/embed.py (uses code/hand.py)
# dry run (labels scrambled), then the real analysis
python code/analysis.py --dryrun --quick --nnull 3 --nboot 50
python code/analysis.py --nnull 200 --nboot 2000 --tag main
python code/figures.py main
```

Runtime: downloads ~60 min at ~20 MB/s; embedding ~85 min in all; analysis ~25 min.

Code adapted from R3-12's code/ (extract, embed preprocessing, ridge, station x day grid CV, bootstrap, null).
