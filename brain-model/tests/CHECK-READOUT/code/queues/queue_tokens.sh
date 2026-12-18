#!/bin/bash
# token extraction queue, one encoder process at a time (2 torch threads; hypnosis inputs build alongside)
export UBM_THREADS=2 OMP_NUM_THREADS=2
PY=python; C=DATA_DIR/check/code
$PY $C/orca_check.py proc
for e in small small_perm0 base base_perm0; do $PY $C/chaos_tokens.py $e; done
for e in small small_perm7 base base_perm7; do $PY $C/orca_check.py tokens $e; done
echo TOKENS_DONE
