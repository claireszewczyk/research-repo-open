#!/bin/bash
export OMP_NUM_THREADS=1 UBM_THREADS=2
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/chaos
$PY $C/chaos_posthoc.py > DATA_DIR/data/chaos_posthoc.log 2>&1
$PY $C/chaos_k1.py small b; $PY $C/chaos_k1.py small_perm0 b
$PY $C/chaos_k1.py base a
while [ ! -f $R/base_perm0_a.json ]; do sleep 30; done
$PY $C/chaos_k1.py base_perm0 a
echo POST_DONE
