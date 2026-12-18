#!/bin/bash
# W4 sleep onset base: one script to rerun everything from scratch (CPU only, ~10-12 h, ~40 GB transient download; peak RAM ~9 GB).
# Needs: python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub
# Copy this code/ folder to DATA_DIR/w4/code first. Every step is resumable (skips finished files).
set -eu
W=DATA_DIR/w4; PY=DATA_DIR/ubenv/bin/python; mkdir -p $W/data $W/results/logs $W/cache
cd $W
# 1. file lists (OpenNeuro S3, Hugging Face)
$PY code/s3list.py ds007181/ > data/ds007181_list.txt
curl -sL -o data/hmc_recordings.parquet https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/recordings/train-00000-of-00001.parquet
# 2. per-night cache (HAND + UBM small/base/PERM-base/no-eye/shared-channel tokens); both labs in parallel, 2 threads each
UBM_THREADS=2 OMP_NUM_THREADS=2 bash code/run_build.sh ds007181 &
UBM_THREADS=2 OMP_NUM_THREADS=2 bash code/run_build.sh hmc &
wait
# 3. all arms (out-of-fold scores), 4 processes
for ds in ds007181 hmc; do
  OMP_NUM_THREADS=1 ATTN_THREADS=1 $PY code/analyze.py cv $ds handz base+handz hand small base perm noeye small+handz &
  OMP_NUM_THREADS=1 ATTN_THREADS=1 $PY code/analyze.py cv $ds perm+handz noeye+handz handz+periph base+handz+periph handz+alpha base+handz+alpha &
  OMP_NUM_THREADS=1 ATTN_THREADS=1 $PY code/analyze.py cv $ds eog emg eog+emg alphaonly time handz+time base+handz+time hand+base stage5_handz &
  OMP_NUM_THREADS=1 ATTN_THREADS=1 $PY code/analyze.py cv $ds stage5_base+handz hgb_handz hgb_handz+periph+alpha hgb_base+handz hgb_base+handz+periph+alpha &
  wait
  # attention arms alone (memory: ~6 GB)
  OMP_NUM_THREADS=4 ATTN_THREADS=4 $PY code/analyze.py cv $ds attn_base attn_perm attn_base+handz attn_perm+handz
done
# exploratory D10: ds007181 on HMC's 4 channels
$PY code/analyze.py cv ds007181 hand4z shared shared+hand4z
# 4. shuffled-label null, 200 reps per dataset, 4 processes
for ds in ds007181 hmc; do
  for k in 0 50 100 150; do OMP_NUM_THREADS=1 $PY code/analyze.py null $ds $k $((k+50)) & done; wait
done
# 5. statistics, kill tests, tables
$PY code/analyze.py report
$PY code/tables.py
