#!/bin/bash
# Fresh process per mouse. Recordings of 24 h or more run one at a time (memory); the rest 2 at a time. Idempotent.
export WORK=${WORK:-DATA_DIR/data/w3work} PYTHONWARNINGS=ignore
cd "$(dirname "$0")/.."
BIG=$(awk -F'\t' 'NR>1 && $9>=24 {print $1}' results/preflight_mssv_files.tsv | sort -u)
for s in $BIG; do DATA_DIR/ubenv/bin/python code/build_mouse.py $s 2>&1 | grep -E "^sub|Error|Killed"; done
ls DATA_DIR/data/ds006366 | grep '^sub-' | grep -v -F -x -f <(echo "$BIG") | xargs -P 2 -I{} sh -c 'DATA_DIR/ubenv/bin/python code/build_mouse.py {} 2>&1 | grep -E "^sub|Error|Killed"'
echo MICE_DONE
