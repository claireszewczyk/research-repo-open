#!/usr/bin/env bash
# Rerun W3 cross-lab human sleep end to end (CPU only; ~5 h build + ~3 h analysis + ~4 h exploratory on 4 CPU / 16 GB).
# Data: s3.amazonaws.com/openneuro.org (ds005555, ds007181, ds005207) and huggingface.co (dronefreak/HMC-Sleep-Staging).
set -euo pipefail
cd "$(dirname "$0")/.."
W=$(pwd)
python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile
PY=DATA_DIR/ubenv/bin/python
mkdir -p results DATA_DIR/data/hmc_meta
for ds in ds005555 ds007181 ds005207; do python3 code/s3list.py $ds > results/s3_$ds.tsv; done
curl -sL -o DATA_DIR/data/hmc_meta/train-00000-of-00001.parquet \
  https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/recordings/train-00000-of-00001.parquet
# 1. features: one fresh process per night, raw files deleted after caching (DATA_DIR/data/work_w3)
$PY code/run_build.py
# 2. primary pre-registered analysis -> results/summary.json (checkpoints in results/fits)
$PY code/analyze.py
# 3. exploratory (deviation D5): HANDz, within- vs cross-lab, base encoder subset, lab ID
OMP_NUM_THREADS=1 $PY code/analyze_explore.py b
OMP_NUM_THREADS=1 $PY code/analyze_explore.py c
$PY code/run_base.py
OMP_NUM_THREADS=1 $PY code/analyze_explore.py a
echo "done: $W/results/summary.json and $W/results/explore_summary.json"
