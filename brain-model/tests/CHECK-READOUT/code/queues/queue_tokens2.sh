#!/bin/bash
export UBM_THREADS=2 OMP_NUM_THREADS=2
PY=python; C=DATA_DIR/check/code
( $PY $C/hyp_check.py tokens small; $PY $C/hyp_check.py tokens small_perm0; echo HYP_SMALL_TOKENS_DONE ) &
( $PY $C/orca_check.py tokens base; $PY $C/orca_check.py tokens base_perm7; echo ORCA_BASE_TOKENS_DONE ) &
wait
( $PY $C/hyp_check.py tokens base ) & ( $PY $C/hyp_check.py tokens base_perm0 ) &
wait
echo ALL_TOKENS_DONE
