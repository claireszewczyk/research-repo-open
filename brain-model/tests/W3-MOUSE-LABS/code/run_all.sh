#!/bin/bash
# One rerun script for W3 mouse sleep across labs. Idempotent: every stage skips work already on disk.
# Needs: python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile
set -u
export WORK=${WORK:-DATA_DIR/data/w3work} PYTHONWARNINGS=ignore
cd "$(dirname "$0")/.."
PY=DATA_DIR/ubenv/bin/python
code/fetch_mssv.sh                      # 6.5 GB, OpenNeuro S3
code/fetch_rat_headers.sh               # rat headers only
$PY code/preflight.py && $PY code/preflight_signal.py
code/build_all_mice.sh                  # fresh process per mouse
code/build_all_rats.sh                  # streams each 2.9 GB rat payload, then deletes it
[ -f $WORK/mouse.npz ] || $PY code/merge_embed.py merge_mouse
$PY code/merge_embed.py hand
for it in mouse_ubm_Cz mouse_perm_Cz mouse_ubm2ch_Cz mouse_ubm_Fp1 mouse_ubm_Fz mouse_ubm_Pz mouse_ubm_Oz mouse_ubm_C3 mouse_ubm_T7 mouse_ubm_O1 rat_ubm_Cz rat_perm_Cz; do
  [ -f $WORK/emb_$it.npy ] || $PY code/merge_embed.py $it      # one process per embedding
done
$PY code/analysis.py results/results.json --nnull 200 | tee logs/analysis.log
$PY code/summarise.py results/results.json > results/summary.md
# Exploratory (post-results; see docs/deviations.md 5 and 7)
NTHREADS=1 $PY code/exploratory.py results/exploratory.json
NTHREADS=1 $PY code/exploratory.py results/exploratory_eeg_only.json --eeg-only
