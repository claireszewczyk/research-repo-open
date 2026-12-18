# R3-1: a human brain model listens to coral reefs

**Verdict: NULL.** A frozen human-EEG foundation model (Universal Brain Model `small`, EEG encoder), fed reef soundscapes as 5 band-envelope "EEG" channels, did not separate healthy from degraded reefs better than standard ecoacoustic indices when one country was held out at a time. Pooled site AUC: UBM 0.650, indices 0.637, scrambled model 0.688; shuffle p = 0.095. It did not transfer to Moreton Bay either (AUC 0.49). Restored reefs scored as healthy, not in between.

## Contents
- `docs/00_hashes.txt`: SHA-256 of the pre-registration (committed before any data download).
- `docs/01_license_summary.md`: data and weight licences, citations (Williams & Jones 2025; Rai 2025).
- `docs/02_data.md`: what was downloaded and selected.
- `docs/03_methods.md`: pipeline as run.
- `docs/04_preregistration.md`: the pre-registration.
- `docs/05_deviations.md`: deviations and clarifications.
- `docs/06_results.md`: all results, boring twins and kill tests.
- `docs/07_verdict.md`: verdict and what was learned.
- `results/*.csv`, `results/summary.json`: every number in the docs.
- `figures/`: fig1 per-country AUC (UBM vs HAND vs PERM vs route A); fig2 Moreton transfer; fig3 restored-site placement; fig4 permutation null.
- `code/`: `extract.py` (audio to envelopes/indices), `fetch_all.py` (download orchestration), `ubm_embed.py` (UBM harness), `select_embed.py` (hour matching, embeddings), `analysis.py` (all tests), `make_figures.py`, `write_results_doc.py`.

## Reproduce
```
python3 -m venv venv && . venv/bin/activate
pip install torch universal-brain mne scikit-learn scipy pandas pyarrow soundfile scikit-maad huggingface_hub matplotlib tabulate
# shard list: work/shards.json (from the HF tree API); then
python code/fetch_all.py            # ~50 GB streamed, ~2 h on 4 CPUs; audio deleted as it goes
python code/select_embed.py ubm,perm,routeA   # ~65 min
python code/analysis.py && python code/make_figures.py && python code/write_results_doc.py
```
CPU only; $0 GPU. UBM weights are CC BY-NC 4.0: non-commercial research only.

## Timeline (UTC, 16 Dec 2026)
03:26 start; 03:36 pre-registration hashed and committed; 03:32-05:21 downloads and extraction (70 MARRS shards + 19 Moreton files); 05:23-06:27 embeddings; 06:28 analysis. Done well inside the hour-6 freeze.
