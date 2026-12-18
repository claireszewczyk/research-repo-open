#!/bin/bash
# Cache label-free features: one fresh process per unit, 2 workers x 2 threads, resumable (skips cached units).
cd "$(dirname "$0")"
PY=DATA_DIR/ubenv/bin/python
W=${S5_WORK:-DATA_DIR/data/work_s5}
jobs() { for lab in getz ds004148 eyes; do while read u; do [ -n "$u" ] && echo "$lab $u"; done < $W/units_$lab.txt; done; }
jobs | xargs -P 2 -L 1 bash -c 'NTHREADS=2 OMP_NUM_THREADS=2 '"$PY"' build.py $0 $1 2>&1 | grep -E "^(getz|ds004148|eyes) |Error|error" || true'
