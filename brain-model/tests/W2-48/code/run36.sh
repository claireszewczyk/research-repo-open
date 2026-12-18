#!/bin/bash
# Build all ds008836 sessions, one fresh process per session, 2 in parallel.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
OUT=${1:-DATA_DIR/data/out36}
mkdir -p $OUT
for s in $(seq -f "sub-%03g" 1 39); do for ses in 1 2; do echo "$s $ses"; done; done | \
  xargs -P 3 -n 2 sh -c 'NTHREADS=2 python '"$(dirname $0)"'/build36.py $0 $1 '"$OUT"' 2>&1 | grep -E "^sub|Error|error" || true'
