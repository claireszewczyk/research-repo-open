#!/bin/bash
# run_build.sh <lab> [<lab> ...] : builds nights in the seeded order until N good nights per lab (50; all for SURREY/EESM19).
# One fresh process per night; resumable; failures logged to meta/failed_<lab>.txt and skipped (next person in order).
cd DATA_DIR
export NTHREADS=${NTHREADS:-2} OMP_NUM_THREADS=${NTHREADS:-2} MKL_NUM_THREADS=${NTHREADS:-2}
for lab in "$@"; do
  N=50; [ "$lab" = SURREY ] && N=99; [ "$lab" = EESM19 ] && N=99
  touch w5m/meta/failed_$lab.txt
  while read -r item; do
    unit=${item%%|*}
    n=$(ls w5m/work/emb/$lab/*.npz 2>/dev/null | wc -l)
    [ "$n" -ge "$N" ] && break
    [ -f "w5m/work/emb/$lab/$unit.npz" ] && continue
    grep -qx "$unit" w5m/meta/failed_$lab.txt && continue
    s=$(date +%s)
    if timeout 3600 ./ubenv/bin/python -I w5m/code/build.py "$lab" "$item" > w5m/logs/build_${lab}_${unit}.log 2>&1; then
      echo "$(date -u +%H:%M:%S) OK $lab $unit $(( $(date +%s)-s ))s $(grep saved w5m/logs/build_${lab}_${unit}.log | cut -c1-120)"
    else
      echo "$unit" >> w5m/meta/failed_$lab.txt
      echo "$(date -u +%H:%M:%S) FAIL $lab $unit: $(grep -v -i warn w5m/logs/build_${lab}_${unit}.log | tail -1 | cut -c1-200)"
      rm -rf DATA_DIR/data/dl/${lab}_${unit}
    fi
  done < w5m/meta/order_$lab.txt
done
