#!/bin/bash
# W5 build orchestration: Surrey + ds007181 in parallel (2 torch threads each), then HMC. Resumable.
W=DATA_DIR/w5f; cd $W
export OMP_NUM_THREADS=2 UBM_THREADS=2
( bash code/run_build.sh ds005207; bash code/run_build.sh hmc ) > results/logs/driver_a.out 2>&1 &
( bash code/run_build.sh ds007181; bash code/run_build.sh hmc ) > results/logs/driver_b.out 2>&1 &
wait
echo "ALL BUILDS DONE $(date -u)" >> results/logs/build_all.log
