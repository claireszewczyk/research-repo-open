#!/bin/bash
# One script to rerun S5 end to end on CPU (about 3-4 h on 4 CPUs, ~1.5 GB cache). OpenNeuro S3 only (all CC0).
set -e
cd "$(dirname "$0")"
[ -x DATA_DIR/ubenv/bin/python ] || python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub lightgbm tabulate
PY=DATA_DIR/ubenv/bin/python
$PY make_lists.py                                   # label-free, seeded, age-stratified draw + reference lists
S5_RES=/tmp/s5_selftest $PY analyze.py selftest     # synthetic planted-structure check
./run_build.sh                                      # cache label-free features, one fresh process per unit (resumable)
$PY analyze.py run                                  # pre-registered analysis -> ../results/results.json
$PY make_tables.py && $PY posthoc.py                                  # ../results/tables.md + csv
