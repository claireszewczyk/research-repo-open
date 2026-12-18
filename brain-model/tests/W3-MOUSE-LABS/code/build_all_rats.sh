#!/bin/bash
# Second dataset: one rat per fresh process, serially (each streams a 2.9 GB payload). Idempotent.
export WORK=${WORK:-DATA_DIR/data/w3work} PYTHONWARNINGS=ignore
cd "$(dirname "$0")/.."
for i in $(seq -w 1 24); do DATA_DIR/ubenv/bin/python code/build_rat.py sub-$i 2>&1 | grep -E "^rat|exists|Error|Killed|Assert"; done
DATA_DIR/ubenv/bin/python code/build_rat.py merge
echo RATS_DONE
