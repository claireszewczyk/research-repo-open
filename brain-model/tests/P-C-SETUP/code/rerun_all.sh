#!/usr/bin/env bash
# One-command rerun of P-C recording-setup detector (CPU only; ~2 h build + ~1-2 h analysis on 4 CPUs).
# Needs: python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub lightgbm
# Data: OpenNeuro S3 only (https://s3.amazonaws.com/openneuro.org). Resumable: rerun the same command after a restart.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=DATA_DIR/ubenv/bin/python
mkdir -p results data/work
# 1) subject plan (deterministic) + features for every harmonisation config, two workers x 2 threads
for w in 0 1; do NTHREADS=2 $PY -I code/build.py $w 2 > results/build_stdout_w$w.txt 2>&1 & done
wait
# 2) all pre-registered analyses -> results/results.json, main_table.csv, ladder.csv
NJOBS=4 $PY -I code/analyze.py > results/analyze_log.txt 2>&1
# 3) tables for the write-up
$PY -I code/report.py
