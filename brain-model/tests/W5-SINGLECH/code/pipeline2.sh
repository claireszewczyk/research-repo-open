#!/bin/bash
# D3 ordering: required ds007181 arms -> ds007181 null (200) -> remaining ds007181 arms -> BOAS fits -> BOAS null. Resumable.
cd DATA_DIR/w5/code; PY=DATA_DIR/ubenv/bin/python; L=DATA_DIR/w5/meta/pipeline.log
REQ="AF:HANDz,AF:UBMz-b+HANDz,AF:PERMz-b+HANDz,AF:TIME,AF:HANDz+TIME,AF:UBMz-b+HANDz+TIME,AC:HANDz,AC:UBMz-b+HANDz,C:HANDz,C:UBMz-b+HANDz"
W5_DSETS=ds007181 W5_NPROC=3 W5_ONLY=$REQ $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_ds007181.log 2>&1
echo "$(date -u +%H:%M) ds007181 required fits done" >> $L
W5_DSETS=ds007181 W5_NPROC=3 NULL_REPS=200 $PY -I analyze.py null >> DATA_DIR/w5/meta/null_ds007181.log 2>&1
echo "$(date -u +%H:%M) ds007181 null done" >> $L
W5_DSETS=ds007181 W5_NPROC=4 $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_ds007181.log 2>&1
echo "$(date -u +%H:%M) ds007181 all fits done" >> $L
while ! grep -q BOAS1DONE $L; do sleep 60; done
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas W5_NPROC=4 $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS fits done" >> $L
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas W5_NPROC=4 NULL_REPS=${BOAS_NULL_REPS:-200} $PY -I analyze.py null >> DATA_DIR/w5/meta/null_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS null done" >> $L
