#!/bin/bash
# Reruns everything for idea #17 from scratch: env check, download, synthetic dry run, per-subject builds, analysis.
# Usage: bash code/run_all.sh   (DATA defaults to DATA_DIR/data; results go to ../results)
set -e
C=$(cd $(dirname $0); pwd); ROOT=$(dirname $C); export DATA=${DATA:-DATA_DIR/data}
PY=python
[ -x $PY ] || { python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas matplotlib eeglabio pymatreader; }
# 1. data (OpenNeuro S3, size-checked)
bash $C/fetch.sh
curl -s -o $DATA/raw/ds003592/participants.tsv https://s3.amazonaws.com/openneuro.org/ds003592/participants.tsv
# 2. synthetic dry run (gate: HAND MAE < 1.5 bpm)
S=$DATA/synth; rm -rf $S
$PY $C/synth.py $S/d1 12 496 1; $PY $C/synth.py $S/d2 8 40 2
bash $C/build_all.sh d1 $S/d1 $S/work/d1 _physio.tsv.gz
bash $C/build_all.sh d2 $S/d2 $S/work/d2 _physio.tsv.gz --light
NBOOT=200 $PY $C/analysis.py $S/work/d1 $S/work/d2 $ROOT/results/synthetic_dryrun 3
# 3. real data, one fresh process per subject
bash $C/build_all.sh d1 $DATA/raw/ds002785 $DATA/work/d1 _recording-respcardiac_physio.tsv.gz
bash $C/build_all.sh d2 $DATA/raw/ds003592 $DATA/work/d2 _task-rest_physio.tsv.gz --light
# 4. pre-registered analysis (200 null reps, 2000 bootstraps) + figures
$PY $C/analysis.py $DATA/work/d1 $DATA/work/d2 $ROOT/results 200 $DATA/raw/ds003592/participants.tsv
$PY $C/figures.py $ROOT/results $ROOT/figures
# 5. exploratory sanity checks (post hoc, not pre-registered)
$PY $C/sanity.py $DATA/work/d1 $DATA/work/d2 $ROOT/results $DATA/raw/ds003592/participants.tsv \
  $DATA/raw/ds002785/sub-0001/func/sub-0001_task-restingstate_acq-mb3_recording-respcardiac_physio.tsv.gz
