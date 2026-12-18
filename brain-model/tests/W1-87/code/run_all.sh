#!/bin/bash
# Reruns everything for idea #87. usage: bash code/run_all.sh [datadir] [nnull]
# Needs: python3 -m venv DATA_DIR/ubenv; pip install torch universal-brain mne scikit-learn scipy pandas matplotlib eeglabio pymatreader
set -e
HERE=$(dirname "$(readlink -f "$0")"); REPO=$(dirname "$HERE")
PY=${PY:-python}
DATA=${1:-DATA_DIR/data87}; NNULL=${2:-200}
FEAT=$DATA/feat

# 0. synthetic dry-run (positive control for the kill tests)
bash "$HERE/run_synth.sh" "$DATA/synth"
for i in $(seq -w 1 8); do $PY "$HERE/build_subject.py" synthDrug s$i none "$DATA/synth/drugfeat" | grep -E "saved|exists" || true; done
$PY "$HERE/h4_drug_transfer.py" "$DATA/synth/feat" "$DATA/synth/drugfeat" synthDrug "$DATA/synth/results/h4_dryrun.json"
mkdir -p "$REPO/results/dryrun_synthetic"; cp "$DATA"/synth/results/*.json "$REPO/results/dryrun_synthetic/"

# 1. fetch (S3 only, size-checked)
for d in ds004577 ds005106 ds004148 ds003825 ds004635; do $PY "$HERE/fetch.py" "$DATA" $d | tail -1; done

# 2. build: one fresh python process per subject (memory), atomic writes, resumable
build() { $PY "$HERE/build_subject.py" "$1" "$2" "$DATA" "$FEAT" 2>&1 | grep -E "saved|exists|Error" || echo "FAILED $1 $2"; }
for s in $(ls "$DATA/ds004577" | grep ^sub-); do build ds004577 $s; done
for s in $(ls "$DATA/ds005106" | grep ^sub-); do build ds005106 $s; done
for s in $(ls "$DATA/ds004148" | grep ^sub-); do build ds004148 $s; done
for s in $(ls "$DATA/ds003825" | grep ^sub-); do build ds003825 $s; done
for s in $(ls "$DATA/ds004635" | grep ^sub-); do build ds004635 $s; done

# 3. analysis (pre-registered) + figures
$PY "$HERE/analysis.py" "$FEAT" "$REPO/results" $NNULL 2000
$PY "$HERE/figures.py" "$REPO/results" "$REPO/figures" || true
echo "H4 (drug transfer) not run: no reachable psychedelic EEG/MEG. When data exist: build them with cond drug/placebo and run h4_drug_transfer.py."
