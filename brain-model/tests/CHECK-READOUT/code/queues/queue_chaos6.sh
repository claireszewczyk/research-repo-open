#!/bin/bash
export OMP_NUM_THREADS=1
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/chaos
NO_EXT=1 $PY $C/chaos_check.py base_perm0 b 200
$PY $C/chaos_k1.py base b; $PY $C/chaos_k1.py base_perm0 b
echo CHAOS6_DONE
