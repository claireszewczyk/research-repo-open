#!/bin/bash
while [ ! -f DATA_DIR/data/check/hyp/h4572_small_perm0.npy ]; do sleep 30; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/hyp
for r in a d b; do [ -f $R/small_perm0_$r.json ] || $PY $C/hyp_check.py run small_perm0 $r; done
echo HYP_PERM_DONE
