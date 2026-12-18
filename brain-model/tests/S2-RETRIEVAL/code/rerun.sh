#!/bin/bash
# One script to rerun S2 end to end on CPU (about 3 h on 4 CPUs). Downloads from OpenNeuro S3 only (CC0).
set -e
cd "$(dirname "$0")"
[ -x DATA_DIR/ubenv/bin/python ] || python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub lightgbm tabulate
PY=DATA_DIR/ubenv/bin/python
$PY make_lists.py                 # label-free unit lists
S2_RES=/tmp/s2_selftest $PY analyze.py selftest
./run_build.sh                    # cache label-free features, one fresh process per unit (resumable)
$PY analyze.py run                # pre-registered analysis -> ../results/results.json
$PY make_tables.py                # tables.md, primary.csv, all_arms.csv, cross_lab.csv
