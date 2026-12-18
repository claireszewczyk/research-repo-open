#!/bin/bash
while pgrep -f queue_chaos2.sh >/dev/null; do sleep 30; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ATTN_THREADS=4
PY=python; C=DATA_DIR/check/code; R=DATA_DIR/check/results/chaos
BEST=$(python3 -c "
import json
c=[(json.load(open('$R/small_'+r+'.json'))['H3']['p'], -json.load(open('$R/small_'+r+'.json'))['H3']['mean_delta'], r) for r in 'bcd']
print(sorted(c)[0][2])")
python3 - "$BEST" <<'P'
import json,sys; f='DATA_DIR/check/results/best_readouts.json'; d=json.load(open(f)); d['chaos']=sys.argv[1]; json.dump(d,open(f,'w'))
P
echo "chaos best readout (D7): $BEST"
NB=200; [ "$BEST" = "b" ] || NB=50
run() { [ -f $R/$1_$2.json ] || $PY $C/chaos_check.py $1 $2 $3; }
run base a 200; run base_perm0 a 200; run base $BEST $NB; run base_perm0 $BEST $NB
echo CHAOS_ALL_DONE
