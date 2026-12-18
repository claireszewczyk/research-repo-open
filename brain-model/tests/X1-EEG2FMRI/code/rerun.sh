#!/bin/sh
# X1 EEG-to-fMRI: full rerun from public data (CPU only, ~8-10 h on 4 CPUs, ~50 GB of downloads streamed and deleted).
set -e
cd "$(dirname "$0")"
python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install torch universal-brain==0.1.1 mne nibabel nilearn scikit-learn scipy pandas pyarrow h5py huggingface_hub hcp_utils
PY="DATA_DIR/ubenv/bin/python -I"
$PY inventory.py                       # S3 listings -> results/inventory.json
$PY extract.py rennes small            # per-person features -> DATA_DIR/x1cache/feat/rennes
$PY extract.py pennstate small         # (own AAS gradient + BCG cleaning) -> DATA_DIR/x1cache/feat/pennstate
$PY analysis.py rennes                 # results/rennes_results.json, rennes_model_table.csv
$PY analysis.py pennstate
$PY report.py                          # results/summary.json + docs/results tables
