#!/bin/bash
# One-shot rerun of W6 seen-image matching (THINGS-EEG). CPU only. ~10 h on 4 CPUs.
# Needs: python3 -m venv DATA_DIR/ubenv; DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas transformers huggingface_hub
set -e
D=$(cd $(dirname "$0"); pwd); PY=DATA_DIR/ubenv/bin/python
export THINGS_DATA=${THINGS_DATA:-DATA_DIR/data/things}; mkdir -p $THINGS_DATA/raw $THINGS_DATA/ev $THINGS_DATA/cache
S3=https://s3.amazonaws.com/openneuro.org/ds003825
for s in 02 03 04 05 07 08 09 10 11 12 13 14 15 16 17 19 20 21 22 24; do
  for e in set fdt; do [ -s $THINGS_DATA/raw/sub-${s}_task-rsvp_continuous.$e ] || curl -s --retry 4 -o $THINGS_DATA/raw/sub-${s}_task-rsvp_continuous.$e $S3/derivatives/eeglab/sub-${s}_task-rsvp_continuous.$e; done
  [ -s $THINGS_DATA/ev/sub-${s}_task-rsvp_events.tsv ] || curl -s --retry 4 -o $THINGS_DATA/ev/sub-${s}_task-rsvp_events.tsv $S3/sub-${s}/eeg/sub-${s}_task-rsvp_events.tsv
done
$PY -c "import sys; sys.path.insert(0,'$D'); import numpy as np, tcommon as T
for s in T.HALF_A+T.HALF_B: np.savez(f'{T.CACHE}/sub-{s}_meta.npz', **T.read_events(s))"
$PY $D/targets.py
bash $D/run_extract.sh                                   # HAND, UBM small/base real+perm, UBM-base EOG
for s in 02 03 04 05 07 08 09 10 11 12 13 14 15 16 17 19 20 21 22 24; do $PY $D/analyze.py $s --arms $(cat $D/arms.txt); done
bash $D/run_phase2.sh                                    # frozen UBM*, 200-rep nulls, kills, UBM+HAND, spelling twin, cross-subject
$PY $D/stats2.py
