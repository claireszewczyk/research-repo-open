#!/bin/bash
# W5 analysis orchestration: per dataset, once its build has finished: all arms (4 processes), then the two 200-rep nulls. Resumable.
W=DATA_DIR/w5f; P=DATA_DIR/ubenv/bin/python; cd $W; mkdir -p results/logs
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for ds in ${DSLIST:-ds005207 ds007181 hmc}; do
  if [ $ds = hmc ]; then until grep -q "ALL BUILDS DONE" results/logs/build_all.log 2>/dev/null; do sleep 120; done
  else until grep -q "BUILD FINISHED $ds" results/logs/build_$ds.log 2>/dev/null; do sleep 120; done; fi
  $P code/analyze.py cv $ds handz base+handz small+handz perm+handz noeye+handz hand small > results/logs/cv_${ds}_a.log 2>&1 &
  $P code/analyze.py cv $ds gbm_hh gbm_hh+pc32 base perm > results/logs/cv_${ds}_b.log 2>&1 &
  $P code/analyze.py cv $ds handz+periph base+handz+periph handz+alpha base+handz+alpha time handz+time base+handz+time > results/logs/cv_${ds}_c.log 2>&1 &
  $P code/analyze.py cv $ds stage5_handz stage5_base+handz eog emg eog+emg alphaonly > results/logs/cv_${ds}_d.log 2>&1 &
  wait
  for k in 0 50 100 150; do $P code/analyze.py null $ds A $k $((k+50)) > results/logs/null_${ds}_A_$k.log 2>&1 & done; wait
  for k in 0 50 100 150; do $P code/analyze.py null $ds B $k $((k+50)) > results/logs/null_${ds}_B_$k.log 2>&1 & done; wait
  echo "ANALYSIS DONE $ds $(date -u)" >> results/logs/analysis.log
done
