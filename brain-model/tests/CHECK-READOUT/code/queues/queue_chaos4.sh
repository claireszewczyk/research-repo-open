#!/bin/bash
while pgrep -f "chaos_check.py base a" >/dev/null; do sleep 30; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 EXT_IF_WIL_BELOW=0.003
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/chaos
run() { [ -f $R/$1_$2.json ] || $PY $C/chaos_check.py $1 $2 $3; }
NO_EXT=1 run small_perm0 b 200
run base b 200
run base_perm0 a 200
python3 -c "import json,sys;d=json.load(open('$R/base_b.json'));sys.exit(0 if d['H3']['p']<0.05 else 1)" && run base_perm0 b 200
echo CHAOS_ALL_DONE
