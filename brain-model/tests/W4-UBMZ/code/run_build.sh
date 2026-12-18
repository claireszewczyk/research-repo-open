#!/bin/bash
# Resumable build: 2 workers x 2 threads, one fresh python process per night, random (seeded) order across both datasets.
cd "$(dirname "$0")"
PY=DATA_DIR/ubenv/bin/python
LOG=../logs; mkdir -p $LOG
python3 -c "
import random
u=[('ds007181',l.strip()) for l in open('../meta/units_ds007181.txt') if l.strip()]+[('ds005207',l.strip()) for l in open('../meta/units_ds005207.txt') if l.strip()]
random.Random(5).shuffle(u); print('\n'.join(f'{a} {b}' for a,b in u))" > ../meta/build_order.txt
worker() {
  sed -n "$1~2p" ../meta/build_order.txt | while read ds u; do
    [ -f DATA_DIR/data/work_w5/$ds/$u.npz ] && continue
    for try in 1 2; do
      NTHREADS=2 timeout 2400 $PY build.py $ds $u >> $LOG/build_$ds.log 2>&1 && break
      echo "FAIL $ds $u try $try" >> $LOG/failures.log
    done
  done
}
worker 1 & worker 2 & wait
echo BUILD_DONE >> $LOG/failures.log
