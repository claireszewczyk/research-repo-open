#!/bin/bash
cd DATA_DIR/w5/code; PY=DATA_DIR/ubenv/bin/python; L=DATA_DIR/w5/meta/pipeline.log
while ! grep -q BOAS1DONE $L; do sleep 30; done
BREQ="H1:HANDz,H1:UBMz-b+HANDz,H1:PERMz-b+HANDz,H1:TIME,H1:HANDz+TIME,H1:UBMz-b+HANDz+TIME,H1:HAND,H1:UBMz-b,H1:PERMz-b,H1:UBMz-s+HANDz,H1:UBMz-s"
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas W5_NPROC=4 W5_ONLY=$BREQ $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS required fits done" >> $L
W5_DSETS=ds007181 W5_NPROC=4 $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_ds007181.log 2>&1
echo "$(date -u +%H:%M) ds007181 all fits done" >> $L
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas W5_NPROC=4 $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS all fits done" >> $L
W5_DSETS=ds007181 W5_NPROC=4 NULL_REPS=200 $PY -I analyze.py null >> DATA_DIR/w5/meta/null_ds007181.log 2>&1
