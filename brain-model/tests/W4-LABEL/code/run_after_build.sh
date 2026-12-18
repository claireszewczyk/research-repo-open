#!/bin/bash
cd DATA_DIR/w4/code
PY=DATA_DIR/ubenv/bin/python
while pgrep -f run_build.sh > /dev/null; do sleep 20; done
W4_TASKS=sleep W4_NPROC=4 $PY analyze.py fit > ../logs/fit_sleep.log 2>&1
W4_TASKS=sleep W4_NPROC=4 $PY analyze.py null > ../logs/null_sleep.log 2>&1
$PY analyze.py boot > ../logs/boot.log 2>&1
W4_TASKS=sleep ATTN_THREADS=4 $PY attn.py > ../logs/attn_sleep.log 2>&1
echo chain done $(date) >> ../logs/chain.log
