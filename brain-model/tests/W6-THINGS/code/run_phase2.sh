#!/bin/bash
# Phase 2 (after phase 1 for all 20 subjects): frozen UBM* from half-A inner validation; nulls, kills, secondaries.
PY=DATA_DIR/ubenv/bin/python
D=$(dirname "$0"); R=$D/../results
$PY $D/analyze.py 02 --arms $(cat $D/arms.txt) 2>&1 | grep -v -i warn       # sub-02 rerun with final solver (D2)
$PY $D/stats.py > /dev/null 2>&1
U=$($PY -c "import json;print(json.load(open('$R/summary.json'))['UBM*'])")
P=${U/-real/-perm}; V=${U#*:}; S=$(echo $U | sed -E 's/UBM-(small|base)-.*/\1/')
echo "UBM*=$U PERM*=$P view=$V"
for s in 02 03 04 05 07 08 09 10 11 12 13 14 15 16 17 19 20 21 22 24; do
  $PY $D/analyze.py $s --arms HAND32,$U,$P --null HAND32 $U $P --reps 200 2>&1 | grep -v -i warn
  $PY $D/analyze.py $s --arms "CAT[$U]+HAND32,HAND32eog,UBM-base-real-eog:$V,UBM-base-real:$V" 2>&1 | grep -v -i warn
  $PY $D/analyze.py $s --arms HAND32,$U --target ortho --tag ortho 2>&1 | grep -v -i warn
done
XV=$V; [ "$V" = "reg" ] && XV=pt
$PY $D/xsub.py HAND32,UBM-$S-real:$XV,UBM-$S-perm:$XV 2>&1 | grep -v -i warn
$PY $D/stats.py
echo PHASE2DONE
