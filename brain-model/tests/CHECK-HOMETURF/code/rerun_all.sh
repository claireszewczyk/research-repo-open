#!/bin/bash
# One-shot rerun of the CHECK home-turf scorecard (CPU only, ~6-8 h on 4 CPUs / 16 GB).
# 1) env  2) S3 listings + file lists  3) downloads (~33 GB)  4) per-unit builds  5) analyses  6) scorecard
set -e
cd "$(dirname "$0")/.."            # repo root: code/ docs/ results/ meta/
[ -x python ] || { python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub tabulate eeglabio; }
PY=python
mkdir -p meta DATA_DIR/data
for d in ds005555 ds004100 ds004148 ds004362 ds005385 ds003061; do $PY code/s3list.py $d meta/$d.tsv; done
$PY code/make_filelists.py           # writes files_<task>.tsv (the seizure list is rebuilt below for ds004100, deviation D1)
$PY - <<'P'
import pandas as pd
L = pd.read_csv("meta/ds004100.tsv", sep="\t", header=None, names=["key","size"])
e = L[L.key.str.endswith("_ieeg.edf")].copy(); e["sub"] = e.key.str.extract(r"(sub-[^/]+)/")[0]; e["task"] = e.key.str.extract(r"task-([a-z]+)")[0]
both = [s for s, t in e.groupby("sub").task.agg(set).items() if {"ictal","interictal"} <= t]
sub = L[L.key.str.extract(r"(sub-[^/]+)/")[0].isin(both) & L.key.str.contains(r"/ieeg/.*_(?:ieeg\.(?:edf|json)|events\.tsv|channels\.tsv)$")]
sub.to_csv("meta/files_seizure.tsv", sep="\t", header=False, index=False)
P
for t in mi p300 eoec sleep age seizure; do code/fetch.sh $t; done
cp meta/ds005385_participants.tsv DATA_DIR/data/ds005385/participants.tsv 2>/dev/null || curl -s https://s3.amazonaws.com/openneuro.org/ds005385/participants.tsv > DATA_DIR/data/ds005385/participants.tsv
for t in eoec mi p300 age sleep seizure; do code/run_build.sh $t 2; done
for t in eoec mi p300 age sleep seizure; do $PY code/analyze.py $t --nnull 100; done
$PY code/scorecard.py
