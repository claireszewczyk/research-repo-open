#!/bin/bash
# 4 single-thread workers over all subjects (lock files prevent duplicates); waits for extraction to finish
cd DATA_DIR/w6/code
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=DATA_DIR/ubenv/bin/python
while ! grep -q ALLDONE ../logs/extract.log; do sleep 60; done
worker() {
  for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_A))"); do $PY analyze.py stage1 A $s 2>&1 | grep -v -i warn; done
  for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_B))"); do $PY analyze.py stage1 B $s 2>&1 | grep -v -i warn; done
}
for w in 1 2 3 4; do worker > ../logs/stage1_w$w.log 2>&1 & sleep 5; done
wait; echo POOLDONE > ../logs/stage1_pool.done
