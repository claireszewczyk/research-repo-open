#!/bin/bash
# embed each person once all their runs are extracted
R=DATA_DIR/r380; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
while :; do
  left=0
  for ds in ds002094 ds008037; do
    jobs=$R/meta/jobs_$ds.txt; [ $ds = ds002094 ] && jobs=$R/meta/ds002094_all.txt
    for sub in $(awk '{print $2}' $jobs | awk -F/ '{print $2}' | sort -u); do
      out=$R/data/feat/$ds/$sub.npz; [ -s $out ] && continue; [ -e $out.tmp.npz ] && { left=$((left+1)); continue; }
      left=$((left+1)); ready=1
      for st in $(awk '{print $2}' $jobs | grep "/$sub/"); do [ -s $R/data/npz/$ds/$(basename $st).npz ] || ready=0; done
      [ $ready = 1 ] || continue
      touch $out.tmp.npz; $R/venv/bin/python -I $R/code/embed_tms.py $ds $sub $out.tmp.npz 2>>$R/logs/embed_tms.err | tail -1 && mv $out.tmp.npz $out
    done
  done
  [ $left = 0 ] && break
  sleep 30
done
echo ALLDONE
