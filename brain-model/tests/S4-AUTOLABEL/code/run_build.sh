#!/bin/bash
# Idempotent: two streams, 2 threads each, one fresh process per unit. Failures logged and skipped.
# Stream A: HMC (shards downloaded one at a time, deleted after) then ZAN. Stream B: BOAS then SURREY.
cd "$(dirname "$0")"; W=DATA_DIR/data/work_s4; DL=DATA_DIR/data/dl_s4; LOG=../logs; mkdir -p $LOG
PY=DATA_DIR/ubenv/bin/python
HF=https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main
one(){ NTHREADS=2 $PY build.py "$@" >> $LOG/build_$S.log 2>&1 || echo "FAIL $*" >> $LOG/build_$S.log; }
streamA(){ S=A
  for s in 0 1; do f=$DL/hmc/s0$s.parquet
    need=$($PY -c "import json;print(' '.join(u for u,v in json.load(open('$W/hmc_shards.json')).items() if v==$s))")
    todo=""; for u in $need; do [ -f $W/hmc/$u.npz ] || todo="$todo $u"; done
    if [ -n "$todo" ]; then [ -f $f ] || curl -sfSL --retry 4 -o $f.part $HF/data/train-0000$s-of-00019.parquet && mv -f $f.part $f 2>/dev/null
      for u in $todo; do one hmc $u $f; done; fi
    rm -f $f; done
  while read u; do one zan $u; done < $W/units_zan.txt; }
streamB(){ S=B; while read u; do one boas $u; done < $W/units_boas.txt; while read u; do one surrey $u; done < $W/units_surrey.txt; }
streamA & streamB & wait; echo BUILD_DONE >> $LOG/build_A.log
