#!/bin/bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 ATTN_THREADS=2
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/orca
while [ ! -f DATA_DIR/data/check/orca/tok_base_perm7.npy ]; do sleep 30; done
run() { [ -f $R/pred_$1_$2.npz ] || $PY $C/orca_check.py lopo $1 $2; }
run base a; run base_perm7 a; run base c; run base_perm7 c     # D7: best small readout for orca = c
$PY $C/orca_check.py summary
echo ORCA_ALL_DONE
