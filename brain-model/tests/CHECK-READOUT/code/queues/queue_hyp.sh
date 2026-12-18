#!/bin/bash
while kill -0 24624 2>/dev/null; do sleep 30; done      # after the chaos/orca token queue
export UBM_THREADS=3 OMP_NUM_THREADS=3
PY=python; C=DATA_DIR/check/code
for e in small small_perm0; do $PY $C/hyp_check.py tokens $e; done
echo HYP_SMALL_TOKENS_DONE
for e in base base_perm0; do $PY $C/hyp_check.py tokens $e; done
echo HYP_TOKENS_DONE
