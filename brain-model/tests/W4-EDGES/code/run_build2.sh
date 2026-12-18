#!/bin/bash
# second worker: ds007181 old, then ds007181 mid, then ds005555 young in reverse (resumable; skips done files)
cd DATA_DIR/w4edges
export NTHREADS=2
{ awk -F, '$1=="ds007181" && $5=="old"' results/recordings.csv; awk -F, '$1=="ds007181" && $5=="mid"' results/recordings.csv; awk -F, '$1=="ds005555" && $5=="young"' results/recordings.csv | tac; } | while IFS=, read ds sub person age group; do
  [ -f work/emb/${ds}_${sub}.npz ] && continue
  [ -f work/emb/${ds}_${sub}.lock ] && continue
  if [ "$ds" = ds005555 ]; then f=DATA_DIR/data/raw/$ds/$sub/eeg/${sub}_task-Sleep_acq-psg_eeg.edf; else f=DATA_DIR/data/raw/$ds/$sub/eeg/${sub}_task-sleep_acq-PSG_eeg.edf; fi
  while [ ! -s "$f" ]; do sleep 20; done
  touch work/emb/${ds}_${sub}.lock
  DATA_DIR/ubenv/bin/python code/build.py $ds $sub 2>&1 | grep -E "saved|exists|Error|error"
  rm -f work/emb/${ds}_${sub}.lock
done
echo BUILD2_ALLDONE
