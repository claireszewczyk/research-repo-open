#!/bin/bash
# hypnosis base cells: (e-a) base a, (e-best) base b (D7: lowest min(P1,P3) p among small b/c/d = b, 0.0536)
while [ ! -f DATA_DIR/data/check/hyp/h4572_base.npy ]; do sleep 30; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/hyp
( [ -f $R/base_a.json ] || $PY $C/hyp_check.py run base a ) &
( [ -f $R/base_b.json ] || $PY $C/hyp_check.py run base b ) &
wait; echo HYP_BASE_DONE
