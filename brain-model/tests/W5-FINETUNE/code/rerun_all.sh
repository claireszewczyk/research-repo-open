#!/usr/bin/env bash
# Rerun W5 light fine-tuning sleep end to end (CPU only; ~0.5 h build, ~0.2 h caching, several h training on
# 4 CPU / 16 GB). Resumable: finished nights, caches and runs are skipped; training resumes from per-epoch
# checkpoints in DATA_DIR/ckpt_w5ft (fine-tuned weights: CC BY-NC derivative, keep local, never upload).
# Data: s3.amazonaws.com/openneuro.org (ds005555, ds007181, ds005207) and huggingface.co (HMC mirror).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub
PY=DATA_DIR/ubenv/bin/python
mkdir -p results DATA_DIR/data/hmc_meta
for ds in ds005555 ds007181 ds005207; do [ -s results/s3_$ds.tsv ] || python3 code/s3list.py $ds > results/s3_$ds.tsv; done
[ -s DATA_DIR/data/hmc_meta/train-00000-of-00001.parquet ] || curl -sL -o DATA_DIR/data/hmc_meta/train-00000-of-00001.parquet \
  https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/recordings/train-00000-of-00001.parquet
# 1. features: pre-registered night selection, one fresh process per night
$PY code/run_build.py
# 2. frozen-part caches (tiny, PERM tiny, xtiny, PERM xtiny; small only if run)
for spec in "tiny" "tiny perm" "xtiny" "xtiny perm"; do NTHREADS=4 $PY code/data.py cache $spec; done
# 3. baselines + frozen probes, then all net runs (2 parallel workers x 2 threads)
bash code/run_jobs.sh
bash code/run_small.sh   # optional phase 5 (UBM-small, setting B)
# 4. analysis
$PY code/analyze.py
echo "done: results/summary.json"
