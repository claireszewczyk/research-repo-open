#!/bin/bash
# One rerun script for W2 #77. Needs the venv at DATA_DIR/ubenv (see README) and about 20 GB of disk.
# Data: OpenNeuro S3 only (ds006890 macaque, ds004473 + ds004770 human). Runtime about 1 h on 4 CPUs.
set -e
cd "$(dirname "$0")/.."
PY=python
mkdir -p DATA_DIR/work
# 1. file listings (pagination helper) used by fetch.sh
for d in ds006890 ds004473 ds004770; do python3 code/s3ls.py $d/ nodelim > DATA_DIR/work/${d}_files.txt; done
# 2. download the pre-registered subset (size-checked)
bash code/fetch.sh
# 3. windows: one fresh process per recording unit
bash code/build_all.sh
# 4. slot positions + embeddings (UBM, PERM0-2, 20 remaps), 4 single-thread workers
$PY -c "import sys; sys.path.insert(0,'code'); import w2lib as L; L.slot_positions()"
for i in 0 1 2 3; do $PY code/embed.py $i 4 & done; wait
# 5. synthetic dry run, then the pre-registered analysis, then labelled post-hoc diagnostics
SYNTH=1 NNULL=3 NBOOT=200 NREMAP=1 OUT=results/dryrun $PY code/analysis.py
$PY code/analysis.py
$PY code/posthoc.py
