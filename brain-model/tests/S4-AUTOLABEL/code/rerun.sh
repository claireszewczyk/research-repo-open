#!/bin/bash
# One script to rerun S4 end to end on CPU (about 1.5 h caching + ~1 h analysis on 4 CPUs).
# Data: OpenNeuro S3 (CC0: ds005555, ds005207, ds007181) and Hugging Face dronefreak/HMC-Sleep-Staging (CC BY 4.0).
set -e
cd "$(dirname "$0")"
[ -x DATA_DIR/ubenv/bin/python ] || python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub lightgbm tabulate
PY=DATA_DIR/ubenv/bin/python
$PY make_lists.py                                  # label-free unit lists (downloads HMC shards 0-2 for ids)
S4_RES=/tmp/s4_selftest $PY analyze.py selftest     # synthetic planted-structure self-test
./run_build.sh                                     # cache label-free features, one fresh process per night (resumable)
$PY analyze.py run                                 # pre-registered analysis -> ../results/results.json
$PY make_tables.py                                 # ../results/tables.md + CSVs
