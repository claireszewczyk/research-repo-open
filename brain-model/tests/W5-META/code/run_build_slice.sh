#!/bin/bash
# run_build_slice.sh <lab> <from> <to> : operational helper (D6) - builds items at positions from..to (1-based) of the
# seeded order, skipping ones already built/failed. Used to add a second worker on ZAN; the final night set is checked
# against "first N passing in order" afterwards.
cd DATA_DIR; lab=$1
export NTHREADS=${NTHREADS:-2} OMP_NUM_THREADS=${NTHREADS:-2}
sed -n "${2},${3}p" w5m/meta/order_$lab.txt | while read -r item; do
  unit=${item%%|*}
  [ -f "w5m/work/emb/$lab/$unit.npz" ] && continue
  grep -qx "$unit" w5m/meta/failed_$lab.txt && continue
  s=$(date +%s)
  if timeout 3600 ./ubenv/bin/python -I w5m/code/build.py "$lab" "$item" > w5m/logs/build_${lab}_${unit}.log 2>&1; then
    echo "$(date -u +%H:%M:%S) OK $lab $unit $(( $(date +%s)-s ))s"
  else
    echo "$unit" >> w5m/meta/failed_$lab.txt; echo "$(date -u +%H:%M:%S) FAIL $lab $unit"; rm -rf DATA_DIR/data/dl/${lab}_${unit}
  fi
done
