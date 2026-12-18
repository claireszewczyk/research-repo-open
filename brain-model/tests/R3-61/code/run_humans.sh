#!/bin/bash
# Run BOAS subjects 1..128 in 3 parallel lanes, one python process per subject.
cd "$(dirname "$0")"
lane() { for s in $(seq $1 3 128); do UB_THREADS=1 python human_extract.py $s >> DATA_DIR/r3-61/logs/human_lane$1.log 2>&1; done; echo LANEDONE >> DATA_DIR/r3-61/logs/human_lane$1.log; }
lane 1 & lane 2 & lane 3 & wait
