#!/bin/bash
# embeds each BOAS session as soon as its npz exists; stops when all 50 done
R=DATA_DIR/r380; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
while :; do
  done_n=0
  for s in $(cut -f1 $R/meta/boas_split.tsv); do
    f=$R/data/feat/sleep/$s.npz; src=$R/data/npz/ds005555/${s}_task-Sleep_acq-psg.npz
    if [ -s $f ]; then done_n=$((done_n+1)); continue; fi
    [ -s $src ] || continue
    $R/venv/bin/python -I $R/code/embed_sleep.py $src $f.tmp.npz 2>>$R/logs/embed_sleep.err | tail -1 && mv $f.tmp.npz $f
  done
  [ $done_n -ge 50 ] && break
  sleep 20
done
echo ALLDONE
