#!/bin/bash
# W5 single-channel sleep: the one rerun script. Rebuilds every feature from OpenNeuro S3, then every fit, null and table.
# Needs: python3 -m venv DATA_DIR/ubenv; DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub threadpoolctl
# Time on 4 CPUs / 16 GB: build ~7 h (primary) + ~1.5 h (BOAS bonus), fits ~1 h, nulls ~2 h. Resumable at every step.
set -e
cd "$(dirname "$0")"
mkdir -p DATA_DIR/w5/meta
for d in ds007181 ds005207 ds005555; do python3 s3list.py $d > DATA_DIR/w5/meta/s3_$d.tsv; done
curl -sf https://s3.amazonaws.com/openneuro.org/ds005555/participants.tsv -o DATA_DIR/w5/meta/ds005555_participants.tsv
./run_build.sh ds005207 ds007181
W5_DSETS=ds007181,ds005207 DATA_DIR/ubenv/bin/python -I analyze.py fit
W5_DSETS=ds007181,ds005207 NULL_REPS=200 DATA_DIR/ubenv/bin/python -I analyze.py null
./run_build.sh ds005555                                     # bonus
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas DATA_DIR/ubenv/bin/python -I analyze.py fit
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas NULL_REPS=${BOAS_NULL_REPS:-200} DATA_DIR/ubenv/bin/python -I analyze.py null
W5_DSETS=ds007181,ds005207 DATA_DIR/ubenv/bin/python -I analyze.py boot
DATA_DIR/ubenv/bin/python -I make_tables.py DATA_DIR/w5/results
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas DATA_DIR/ubenv/bin/python -I boas_report.py
