#!/bin/bash
# Dry-run of the whole pipeline on synthetic data. usage: bash run_synth.sh <outroot>
set -e
PY=python; HERE=$(dirname "$(readlink -f "$0")"); OUT=${1:-DATA_DIR/data87/synth}
for ds in synthA_inf synthA_ad synthB_inf synthB_ad; do for i in $(seq -w 1 8); do
  $PY "$HERE/build_subject.py" $ds s$i none "$OUT/feat" 2>&1 | grep -E "saved|exists|Error|error" ; done; done
$PY "$HERE/analysis.py" "$OUT/feat" "$OUT/results" 3 50
