#!/bin/bash
# W5 sleep onset follow-up: ONE script that reruns everything from scratch (CPU only; ~10-14 h on 4 cores; ~50 GB transient download; peak RAM ~9 GB).
# Needs: python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub
# Copy this code/ folder to DATA_DIR/w5f/code first. Every step is resumable (finished nights, arms and null reps are skipped).
set -eu
W=DATA_DIR/w5f; PY=DATA_DIR/ubenv/bin/python; mkdir -p $W/data $W/results/logs $W/cache; cd $W
# 1. file lists (OpenNeuro S3, Hugging Face)
[ -s data/ds005207_list.txt ] || $PY code/s3list.py ds005207/ > data/ds005207_list.txt
[ -s data/ds007181_list.txt ] || $PY code/s3list.py ds007181/ > data/ds007181_list.txt
[ -s data/hmc_recordings.parquet ] || curl -sL -o data/hmc_recordings.parquet https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/recordings/train-00000-of-00001.parquet
rmdir cache/hmc/shard*.lock 2>/dev/null || true   # stale locks from an interrupted run
# 2. per-night caches: Surrey + ds007181 in parallel, then HMC (one fresh process per night, atomic)
bash code/build_all.sh
# 3. arms (out-of-fold scores) and nulls, 4 processes at a time
bash code/run_analysis.sh
# 4. statistics, kill tests, verdict, tables
$PY code/analyze.py report > results/logs/report.log 2>&1
$PY code/tables.py >> results/logs/report.log 2>&1
