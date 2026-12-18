#!/bin/bash
# One-shot rerun of W2 #76 (substitute test on ds003570). CPU only, ~2-3 h, ~1.3 GB peak disk per subject.
# Needs: python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas joblib
set -e
cd "$(dirname "$0")/.."
mkdir -p results/subjects
curl -s https://s3.amazonaws.com/openneuro.org/ds003570/participants.tsv > results/participants.tsv
sha256sum -c docs/00_hashes.txt || echo "WARNING: preregistration docs differ from the hashed versions"
bash code/build_all.sh                       # fresh process per subject, writes results/subjects/sub-XXX.npz
python code/analysis.py # writes results/analysis/main.json, null_values.json, person_scores.npz
python code/posthoc_univariate.py   # post-hoc, exploratory
python code/report.py   # writes results/results_table.md
