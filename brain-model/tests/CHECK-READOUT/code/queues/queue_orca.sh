#!/bin/bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 ATTN_THREADS=2
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/orca
while [ ! -f DATA_DIR/data/check/orca/tok_small_perm7.npy ]; do sleep 30; done
run() { [ -f $R/pred_$1_$2.npz ] || $PY $C/orca_check.py lopo $1 $2; }
run hand a; run hand_full a; run small a; run small_perm7 a
run small b; run small_perm7 b; run small d; run small_perm7 d; run hand d
run small c; run small_perm7 c
$PY $C/orca_check.py summary
echo ORCA_SMALL_DONE
