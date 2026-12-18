#!/bin/bash
# Resumable build: one fresh process per night; raw files deleted after caching.
# usage: run_build.sh ds007181|hmc   (env UBM_THREADS sets torch threads)
set -u
W=DATA_DIR/w5f; PY=DATA_DIR/ubenv/bin/python; D=$W/data/tmp_$1_$$; mkdir -p $D $W/cache/$1 $W/results/logs
fetch() { for i in 1 2 3 4 5; do curl -sfL -o "$2.part" "$1" && mv "$2.part" "$2" && return 0; sleep $((i*10)); done; return 1; }
if [ "$1" = ds007181 ]; then
  for s in $(grep 'PSG_eeg.edf' $W/data/ds007181_list.txt | awk '{print $2}' | sed 's#.*/\(sub-[0-9]*\)_.*#\1#'); do
    [ -f $W/cache/ds007181/$s.npz ] && continue
    B=https://s3.amazonaws.com/openneuro.org/ds007181/$s/eeg/${s}_task-sleep_acq-PSG
    fetch ${B}_eeg.edf $D/$s.edf && fetch ${B}_events.tsv $D/$s.tsv || { echo "FETCH FAIL $s" >> $W/results/logs/build_ds007181.log; continue; }
    $PY $W/code/build_night.py ds007181 $s $D/$s.edf $D/$s.tsv 2>&1 | grep -v -i "warning\|dead_code\|INFO" >> $W/results/logs/build_ds007181.log
    rm -f $D/$s.edf
  done
elif [ "$1" = ds005207 ]; then
  for s in $(grep -E 'sourcedata/sub-[0-9]+/ses-001/VAL[0-9]+_psg\.edf$' $W/data/ds005207_list.txt | awk '{print $2}' | sed 's#.*sourcedata/\(sub-[0-9]*\)/.*#\1#'); do
    [ -f $W/cache/ds005207/$s.npz ] && continue
    ke=$(grep -E "sourcedata/$s/ses-001/VAL[0-9]+_psg\.edf$" $W/data/ds005207_list.txt | awk '{print $2}')
    kp=$(grep -F "sourcedata/$s/ses-001/" $W/data/ds005207_list.txt | grep -F "_Sleep profile_psg.txt" | cut -d' ' -f2-)
    fetch https://s3.amazonaws.com/openneuro.org/$ke $D/$s.edf && fetch "https://s3.amazonaws.com/openneuro.org/${kp// /%20}" $D/$s.txt || { echo "FETCH FAIL $s" >> $W/results/logs/build_ds005207.log; continue; }
    $PY $W/code/build_night.py ds005207 $s $D/$s.edf $D/$s.txt 2>&1 | grep -v -i "warning\|dead_code\|INFO" >> $W/results/logs/build_ds005207.log
    rm -f $D/$s.edf
  done
else
  for sh in 00 02 05 06 07 10 14 16 17; do
    recs=$($PY -c "
import pandas as pd,sys; d=pd.read_parquet('$W/data/hmc_recordings.parquet'); import numpy as np
d=d[d.prefilter.apply(lambda p:'LP:35.0Hz' in p[0]) & (d.n_W>=10) & (d.n_N1>=10)]
print(' '.join(d.recording))")
    todo=""; for r in $recs; do [ -f $W/cache/hmc/$r.npz ] || todo="$todo $r"; done
    F=$D/shard$sh.parquet
    [ -z "$todo" ] && continue
    mkdir $W/cache/hmc/shard$sh.lock 2>/dev/null || continue   # W5: two drivers share HMC; one per shard
    [ -f $F ] || fetch https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/data/train-000$sh-of-00019.parquet $F || { echo "FETCH FAIL shard $sh" >> $W/results/logs/build_hmc.log; continue; }
    inshard=$($PY -c "import pyarrow.parquet as pq; print(' '.join(sorted(set(pq.read_table('$F',columns=['recording']).column(0).to_pylist()))))")
    for r in $inshard; do
      case " $todo " in *" $r "*) $PY $W/code/build_night.py hmc $r $F 2>&1 | grep -v -i "warning\|dead_code\|INFO" >> $W/results/logs/build_hmc.log;; esac
    done
    rm -f $F; rmdir $W/cache/hmc/shard$sh.lock
  done
fi
echo "BUILD FINISHED $1" >> $W/results/logs/build_$1.log
