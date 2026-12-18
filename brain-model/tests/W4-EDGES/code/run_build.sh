#!/bin/bash
# run_build.sh: fresh python process per recording; resumable (skips existing npz); waits for downloads.
cd DATA_DIR/w4edges
export NTHREADS=2
tail -n +2 results/recordings.csv | while IFS=, read ds sub person age group; do
  [ -f work/emb/${ds}_${sub}.npz ] && continue
  [ -f work/emb/${ds}_${sub}.lock ] && continue
  if [ "$ds" = ds005555 ]; then f=DATA_DIR/data/raw/$ds/$sub/eeg/${sub}_task-Sleep_acq-psg_eeg.edf; else f=DATA_DIR/data/raw/$ds/$sub/eeg/${sub}_task-sleep_acq-PSG_eeg.edf; fi
  while [ ! -s "$f" ]; do sleep 20; done
  touch work/emb/${ds}_${sub}.lock
  for try in 1 2; do
    DATA_DIR/ubenv/bin/python code/build.py $ds $sub 2>&1 | grep -E "saved|exists|Error|error" && break
  done
  rm -f work/emb/${ds}_${sub}.lock
done
echo BUILD_ALLDONE
