#!/bin/bash
# One script to rerun S3 end to end on CPU (about 3 h of caching + ~40 min of analysis on 4 CPUs).
# Data: OpenNeuro S3 (CC0) and the HMC Hugging Face mirror (CC BY 4.0). No GPU.
set -e
cd "$(dirname "$0")"
[ -x DATA_DIR/ubenv/bin/python ] || python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub lightgbm tabulate
PY=DATA_DIR/ubenv/bin/python
mkdir -p DATA_DIR/data/hmc_s3
for i in 00003 00004 00005; do                      # HMC shards 3-5 (SN026-SN049); W6 used shards 0-2
  f=DATA_DIR/data/hmc_s3/train-$i.parquet
  if [ ! -s $f ]; then
    curl -sfL --retry 4 -o $f.part "https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/data/train-$i-of-00019.parquet"
    mv $f.part $f
  fi
done
$PY make_lists.py                                   # label-free unit lists
S3_RES=/tmp/s3_selftest $PY analyze.py selftest     # synthetic planted-structure self-test
./run_build.sh                                      # label-free features, one fresh process per unit (resumable)
$PY analyze.py run                                  # pre-registered analysis -> ../results/results.json
$PY make_tables.py                                  # tables.md, primary.csv, kills.csv, per_class.csv, all_arms.csv
[ -f posthoc.py ] && $PY posthoc.py                 # optional post hoc, if present
$PY posthoc_pretrain.py                              # D-2 pretraining-overlap split
