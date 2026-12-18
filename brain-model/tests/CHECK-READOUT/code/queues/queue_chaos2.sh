#!/bin/bash
# after the first chaos queue: (re)run cells needing the D6 extension, missing cells, and base-encoder cells
while kill -0 27724 2>/dev/null; do sleep 20; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ATTN_THREADS=4
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/chaos
run() { [ -f $R/$1_$2.json ] || $PY $C/chaos_check.py $1 $2 $3; }
for f in small_c small_perm0_c; do
  [ -f $R/$f.json ] && python3 -c "import json,sys;d=json.load(open('$R/$f.json'));sys.exit(0 if d['H3']['p']<=0.05 else 1)" && rm $R/$f.json
done
run small d 50; run small b 200; run small_perm0 b 200; run small c 50; run small_perm0 c 50
echo CHAOS_SMALL2_DONE
