#!/bin/bash
# run_build.sh <task> [P]: one fresh python process per unit, P in parallel, 4/P torch threads each.
T=$1; NP=${2:-2}; PY=python; cd DATA_DIR/check
export NTHREADS=$((4 / NP)) OMP_NUM_THREADS=$((4 / NP)) OPENBLAS_NUM_THREADS=$((4 / NP)) MKL_NUM_THREADS=$((4 / NP))
$PY code/build.py $T list | xargs -P $NP -I{} sh -c "$PY code/build.py $T {} >> DATA_DIR/data/work_check/build_$T.log 2>&1 || echo FAIL {} >> DATA_DIR/data/work_check/build_$T.log"
echo "done $T $(date)" >> DATA_DIR/data/work_check/build_$T.log
