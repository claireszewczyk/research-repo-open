#!/bin/bash
cd DATA_DIR/w6/code
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=DATA_DIR/ubenv/bin/python
while [ ! -f ../logs/stage1_pool.done ]; do sleep 30; done
$PY stage2.py select > ../logs/select.log 2>&1
ALL="$(for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_A))"); do echo A:$s; done) $(for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_B))"); do echo B:$s; done)"
echo $ALL | tr ' ' '\n' | xargs -P 4 -I{} sh -c 'd=$(echo {} | cut -d: -f1); s=$(echo {} | cut -d: -f2); '$PY' stage2.py kills $d $s 2>&1 | grep -v -i warn' > ../logs/kills.log 2>&1
OMP_NUM_THREADS=2 $PY stage2.py cross B > ../logs/cross_B.log 2>&1 &
OMP_NUM_THREADS=2 $PY stage2.py cross A > ../logs/cross_A.log 2>&1
wait
$PY stage2.py report > ../logs/report.log 2>&1
echo STAGE2DONE >> ../logs/report.log
