#!/bin/bash
# Idempotent: two streams, 2 threads each, one fresh process per unit. Failures are logged and skipped.
cd "$(dirname "$0")"; W=DATA_DIR/data/work_s2; LOG=../logs; mkdir -p $LOG
PY=DATA_DIR/ubenv/bin/python
stream(){ while read lab unit; do NTHREADS=2 $PY build.py $lab $unit >> $LOG/build_$1.log 2>&1 || echo "FAIL $lab $unit" >> $LOG/build_$1.log; done; }
{ sed 's/^/eyes /' $W/units_eyes.txt; awk 'NR%2==1' $W/units_boas.txt | sed 's/^/boas /'; } | stream A &
{ sed 's/^/surrey /' $W/units_surrey.txt; awk 'NR%2==0' $W/units_boas.txt | sed 's/^/boas /'; } | stream B &
wait; echo BUILD_DONE >> $LOG/build_A.log
