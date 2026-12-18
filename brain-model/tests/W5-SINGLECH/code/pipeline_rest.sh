#!/bin/bash
# waits for the primary build, then: ds007181 fits -> ds007181 null (200) -> BOAS build -> BOAS fits -> BOAS null. Resumable.
cd DATA_DIR/w5/code
PY=DATA_DIR/ubenv/bin/python
while ! grep -q ALLDONE DATA_DIR/w5/meta/build_main.log; do sleep 60; done
echo "$(date -u +%H:%M) primary build done" >> DATA_DIR/w5/meta/pipeline.log
W5_DSETS=ds007181 W5_NPROC=3 $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_ds007181.log 2>&1
echo "$(date -u +%H:%M) ds007181 fits done" >> DATA_DIR/w5/meta/pipeline.log
W5_DSETS=ds007181 W5_NPROC=3 NULL_REPS=200 $PY -I analyze.py null >> DATA_DIR/w5/meta/null_ds007181.log 2>&1
echo "$(date -u +%H:%M) ds007181 null done" >> DATA_DIR/w5/meta/pipeline.log
./run_build.sh ds005555 > DATA_DIR/w5/meta/build_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS build done" >> DATA_DIR/w5/meta/pipeline.log
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas W5_NPROC=4 $PY -I analyze.py fit >> DATA_DIR/w5/meta/fit_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS fits done" >> DATA_DIR/w5/meta/pipeline.log
W5_DSETS=ds005555 W5_RES=DATA_DIR/w5/results_boas W5_NPROC=4 NULL_REPS=200 $PY -I analyze.py null >> DATA_DIR/w5/meta/null_boas.log 2>&1
echo "$(date -u +%H:%M) BOAS null done" >> DATA_DIR/w5/meta/pipeline.log
