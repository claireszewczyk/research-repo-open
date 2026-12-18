#!/bin/bash
# One-command rerun of W2 #48 on a 4-CPU / 16 GB machine (about 1.5-2 h).
# Needs: python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile neurokit2 joblib
set -e
D=$(cd "$(dirname "$0")" && pwd)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p DATA_DIR/data/beh1787 && cd DATA_DIR/data/beh1787 && \
  curl -sf -o mw.zip https://s3.amazonaws.com/openneuro.org/ds001787/code/MW_Current_TextFileBIDS.zip && unzip -oq mw.zip
"$D/run36.sh" DATA_DIR/data/out36            # primary: ds008836 (range-fetched rating segments)
"$D/run1787.sh" DATA_DIR/data/out1787        # second: ds001787
cd "$D"
NJOBS=4 python analysis.py DATA_DIR/data/out36 "$D/../results/primary_ds008836.json" --nnull 200
NJOBS=4 python analysis.py DATA_DIR/data/out1787 "$D/../results/second_ds001787.json" --nnull 200
python report.py "$D/../results"
