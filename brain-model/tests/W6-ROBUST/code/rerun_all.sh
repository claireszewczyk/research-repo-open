#!/bin/bash
# W6 robustness under signal damage: one rerun script (after code/download.sh has fetched the data).
# Builds only the 27 primary conditions (secondary ones were not completed; see docs/deviations.md). 3 build jobs to stay under 15 GB RAM.
# 1) label-free prep per night, 2) damage + features + embeddings per night (fresh process each,
# artefact donor = next night in the list), 3) per-lab analysis, 4) cross-lab verdict tables.
set -u
cd DATA_DIR/w6/code
PY=DATA_DIR/ubenv/bin/python
JOBS=DATA_DIR/w6/meta/jobs.txt
: > $JOBS
for lab in HMC ZAN; do
  if [ $lab = HMC ]; then units=$(cat DATA_DIR/w6/meta/hmc_selected.txt); else units=$(cut -d/ -f2 DATA_DIR/w6/meta/zan_selected.txt); fi
  arr=($units); n=${#arr[@]}
  for i in $(seq 0 $((n-1))); do echo "$lab ${arr[$i]} ${arr[$(( (i+1) % n ))]}" >> $JOBS; done
done
cut -d' ' -f1,2 $JOBS | xargs -P 3 -L 1 sh -c 'NTHREADS=1 '$PY' prep.py $0 $1 2>&1 | grep -v "Warn\|INFO"'
cat $JOBS | xargs -P 3 -L 1 sh -c 'NTHREADS=1 '$PY' build.py $0 $1 $2 main 2>&1 | grep -v "Warn\|INFO" | grep "DONE\|Error\|error"'
# one lab at a time, so two LightGBM thread pools never compete (see deviations)
for lab in HMC ZAN; do $PY analyze.py $lab 2>&1 | grep -v "Warn\|INFO"; done
$PY verdict.py
