#!/bin/bash
# Fresh process per unit; two parallel streams x 2 threads.
cd DATA_DIR/w6/code
PY=DATA_DIR/ubenv/bin/python
HMC=$($PY -c "import json;print(' '.join(sorted(json.load(open('DATA_DIR/w6/results/preflight.json'))['hmc']['units'])))")
ZAN=$(ls DATA_DIR/data/ds007181)
EYES=$(ls DATA_DIR/data/ds004148)
MI=$(ls DATA_DIR/data/ds004362)
( for u in $HMC; do NTHREADS=2 $PY build.py hmc $u 2>>../scratch/build_err.log | tail -1; done
  for u in $MI; do NTHREADS=2 $PY build.py mi $u 2>>../scratch/build_err.log | tail -1; done
  for u in $(echo $EYES | tr ' ' '\n' | tac); do NTHREADS=2 $PY build.py eyes $u 2>>../scratch/build_err.log | tail -1; done ) &
( for u in $ZAN; do NTHREADS=2 $PY build.py zan $u 2>>../scratch/build_err.log | tail -1; done
  for u in $EYES; do NTHREADS=2 $PY build.py eyes $u 2>>../scratch/build_err.log | tail -1; done ) &
wait; echo BUILD_DONE
