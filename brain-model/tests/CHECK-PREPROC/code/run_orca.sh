#!/bin/bash
# Orca A/B: embed each variant in a fresh process, then LOPO per arm (3 parallel, 1 thread each).
cd DATA_DIR/check; PY=python
export HF_HUB_DISABLE_PROGRESS_BARS=1 ORCA_RES=DATA_DIR/past/orca/results
for v in V0 V1 V2 V3 V4 V5 V6; do [ -f DATA_DIR/data/oab/$v.npz ] || NT=${NT:-2} $PY code/orca_ab.py embed $v; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for a in UBM_V0 PERM7_V0 HAND UBM+HAND_V0 UBM_V1 UBM_V2 UBM_V3 UBM_V4 UBM_V5 UBM_V6 PERM7_V6 UBM+HAND_V6; do
  [ -f "DATA_DIR/data/oab/pred_$a.npz" ] || echo $a; done | xargs -P ${NLOPO:-3} -I{} $PY code/orca_ab.py lopo {}
echo ORCA_DONE
