#!/usr/bin/env bash
# Phase 5 (pre-registered "only if time allows"): UBM-small, last block, setting B, FT arm (+ frozen-small probe).
set -uo pipefail
cd "$(dirname "$0")/.."
PY=DATA_DIR/ubenv/bin/python
run() { NTHREADS=${NT:-2} OMP_NUM_THREADS=${NT:-2} $PY code/"$@" >> results/logs/$(echo "$@" | tr ' /' '__').log 2>&1 || echo "FAIL $*" >> results/logs/FAILS.txt; }
export -f run; export PY
NTHREADS=4 $PY code/data.py cache small >> results/logs/cache_small.log 2>&1
{ for s in 0 1 2; do for L in BOAS HMC ZAN SURREY; do echo "train.py B $L ft small $s"; done; done; } | xargs -P 2 -I{} bash -c 'run {}'
for s in 0 1 2; do for L in BOAS HMC ZAN SURREY; do NT=4 run gbm.py B $L $s; done; done
date -u +"%FT%TZ phase5 (small) finished" >> results/logs/phases.txt
