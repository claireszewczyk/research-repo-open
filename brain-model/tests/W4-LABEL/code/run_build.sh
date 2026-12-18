#!/bin/bash
# run_build.sh: build every person of every task, one fresh process per person, 2 workers x 2 threads. Resumable.
cd "$(dirname "$0")"
PY=DATA_DIR/ubenv/bin/python
export NTHREADS=2 W4_TOKENS=1
for T in mi eoec sleep; do
  $PY build.py $T list > ../meta/units_$T.txt
  cat ../meta/units_$T.txt | xargs -P 2 -I{} bash -c "$PY build.py $T {} >> ../logs/build_$T.log 2>&1 || echo FAIL $T {} >> ../logs/build_fail.log"
  echo "built $T $(date)"
done
