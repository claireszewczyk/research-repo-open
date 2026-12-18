#!/bin/bash
# rerun_all.sh: reproduce W4 label efficiency end to end (~4-5 h on 4 CPU / 16 GB, ~16 GB download, ~25 GB cache).
# Data: OpenNeuro S3 only (ds005555, ds004148, ds004362; CC0). UBM weights from Hugging Face (CC BY-NC 4.0).
set -e
cd "$(dirname "$0")"
[ -x DATA_DIR/ubenv/bin/python ] || { python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub matplotlib threadpoolctl; }
PY=DATA_DIR/ubenv/bin/python
mkdir -p ../meta ../logs ../results
for d in ds005555 ds004148 ds004362; do python3 s3list.py $d ../meta/$d.tsv; done
(cd .. && python3 code/make_filelists.py && for t in mi eoec sleep; do ./code/fetch.sh $t; done)
./run_build.sh                                   # one fresh process per person; resumable; caches in DATA_DIR/data/work_w4
$PY analyze.py fit                               # all arms x tasks x C (resumable)
$PY analyze.py null                              # 200-rep shuffled-label null on the primary (resumable)
$PY attn.py                                      # S7 attention pooling secondary (resumable)
$PY analyze.py boot                              # hierarchical bootstrap, Holm, kill tests, verdict, plot
$PY attn.py --summary
$PY make_tables.py
# synthetic dry run of the analysis (no real data needed): $PY analyze.py fit --dry && $PY analyze.py null --dry && $PY analyze.py boot --dry
