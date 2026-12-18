#!/bin/bash
# One-shot rerun of W6 label-free similarity search (CPU only, ~3 h on 4 CPUs).
set -e
python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile pyriemann lightgbm
cd "$(dirname "$0")"
./download.sh                                   # OpenNeuro S3 + HF HMC mirror (CC BY 4.0)
DATA_DIR/ubenv/bin/python preflight.py        # reachability + label counts -> results/preflight.json
NTHREADS=4 DATA_DIR/ubenv/bin/python analyze.py selftest
./run_build.sh                                  # fresh process per unit; caches HAND/AMP/UBM/PERM features
DATA_DIR/ubenv/bin/python analyze.py run      # retrieval, bootstrap, permutation null, kill tests -> results/results.json
DATA_DIR/ubenv/bin/python make_tables.py      # results/*.csv and results.md tables
