#!/usr/bin/env bash
# Rerun W5 trained head cross-lab sleep end to end (CPU only, 4 CPUs / 16 GB; ~3.5 h build + ~5 h analysis).
# Data: s3.amazonaws.com/openneuro.org (ds005555, ds007181, ds005207) and huggingface.co (dronefreak/HMC-Sleep-Staging).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile
PY=DATA_DIR/ubenv/bin/python
mkdir -p results DATA_DIR/data/hmc_meta
for ds in ds005555 ds007181 ds005207; do python3 code/s3list.py $ds > results/s3_$ds.tsv; done
curl -sL -o DATA_DIR/data/hmc_meta/train-00000-of-00001.parquet \
  https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/recordings/train-00000-of-00001.parquet
# 1. features: one fresh process per night (HAND + UBM-base / PERM-base token sequences, fp16); raw files deleted after caching
$PY code/run_build.py
# 2. analysis (every fit checkpointed in results/fits; rerunning a stage resumes)
export OMP_NUM_THREADS=2 NTHREADS=2
$PY code/analyze.py prep
$PY code/analyze.py gbm
$PY code/analyze.py lam --shard=0/2 & $PY code/analyze.py lam --shard=1/2; wait
$PY code/analyze.py heads --shard=0/2 & $PY code/analyze.py heads --shard=1/2; wait
$PY code/analyze.py labidref
$PY code/analyze.py null --shard=0/2 & $PY code/analyze.py null --shard=1/2; wait
$PY code/analyze.py within --shard=0/2 & $PY code/analyze.py within --shard=1/2; wait
$PY code/analyze.py stats
$PY code/posthoc.py   # post-hoc, exploratory (D5)
echo "done: results/summary.json, results/posthoc_stacker.json"
