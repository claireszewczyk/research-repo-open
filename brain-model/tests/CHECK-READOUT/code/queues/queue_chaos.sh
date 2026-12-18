#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ATTN_THREADS=2
PY=python; C=DATA_DIR/check/code
run() { [ -f DATA_DIR/check/results/chaos/$1_$2.json ] || $PY $C/chaos_check.py $1 $2 $3; }
run hand a 0
run small a 200
run small b 200
run small_perm0 b 200
run small d 50
run small_perm0 d 50
run small c 50
run small_perm0 c 50
echo CHAOS_SMALL_DONE
