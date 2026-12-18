#!/bin/bash
# One-command rerun of W2 #70 (chaos vs seizure). CPU only; ~1.5-2 h on 4 CPUs / 16 GB.
# Setup: python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne \
#        scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile openpyxl mpmath
set -e
cd "$(dirname "$0")"
PY=python
mkdir -p ../results DATA_DIR/data/work
# 1. S3 key listings + sidecars (labels) + ds003029 clinical SOZ table
$PY s3list.py ds003029 ../results/ds003029_keys.tsv
$PY s3list.py ds004100 ../results/ds004100_keys.tsv
B=https://s3.amazonaws.com/openneuro.org
for ds in ds003029 ds004100; do
  grep -E "(_events.tsv|_ieeg.json|_channels.tsv)" ../results/${ds}_keys.tsv | cut -f1 | grep -v sourcedata | \
    xargs -P 16 -I{} sh -c 'mkdir -p DATA_DIR/data/meta/$(dirname {}) && curl -s -o DATA_DIR/data/meta/{} '$B'/{}'
done
mkdir -p DATA_DIR/data/clin && curl -s -o DATA_DIR/data/clin/clin.xlsx $B/ds003029/sourcedata/clinical_data_summary.xlsx
(cd DATA_DIR/data && $PY DATA_DIR/w2/code/survey.py)
# 2. windows, one fresh process per subject
./build_all.sh
# 3. synthetic signals + surrogates
$PY synth.py
# 4. embeddings (UBM, PERM0-2) + HAND, cached
./embed_all.sh
# 5. all pre-registered tests (200-rep shuffled-label null)
$PY analysis.py --nnull 200
