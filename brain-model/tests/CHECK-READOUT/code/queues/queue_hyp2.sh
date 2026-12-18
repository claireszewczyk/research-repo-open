#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ATTN_THREADS=2
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/hyp; T=DATA_DIR/data/check/hyp
run() { [ -f $R/$1_$2.json ] || $PY $C/hyp_check.py run $1 $2; }
( while [ ! -f $T/h4572_small.npy ]; do sleep 30; done; run small a; run small b; run small d; run small c; run small cp ) &
( run hand d; while [ ! -f $T/h4572_small_perm0.npy ]; do sleep 30; done; run small_perm0 a; run small_perm0 b; run small_perm0 d; run small_perm0 c ) &
wait
echo HYP_SMALL_DONE
