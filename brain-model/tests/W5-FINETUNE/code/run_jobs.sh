#!/usr/bin/env bash
# All model runs in pre-registered priority order. Each job is resumable/skips if done. Logs -> results/logs/.
set -uo pipefail
cd "$(dirname "$0")/.."
PY=DATA_DIR/ubenv/bin/python
mkdir -p results/logs
SEEDS="0 1 2"; ASEEDS="${ASEEDS:-0 1 2}"
LABS="BOAS HMC ZAN SURREY"
run() { NTHREADS=${NT:-2} OMP_NUM_THREADS=${NT:-2} $PY code/"$@" >> results/logs/$(echo "$@" | tr ' /' '__').log 2>&1 || echo "FAIL $*" >> results/logs/FAILS.txt; }
export -f run; export PY
# phase 1: GBM-HAND + frozen probes (4 parallel, 1 thread)
{ for s in $SEEDS; do for L in $LABS; do echo "gbm.py B $L $s"; done; done
  for s in $ASEEDS; do for L in $LABS; do for f in 0 1 2; do echo "gbm.py A $L$f $s"; done; done; done; } |
  NT=1 xargs -P 4 -I{} bash -c 'run {}'
# phase 2: setting B, tiny, three net arms
{ for s in $SEEDS; do for L in $LABS; do for a in ft pft cnn; do echo "train.py B $L $a tiny $s"; done; done; done; } |
  xargs -P 2 -I{} bash -c 'run {}'
date -u +"%FT%TZ phase2 (setting B tiny) finished" >> results/logs/phases.txt
# phase 3: setting A, tiny
{ for s in $ASEEDS; do for L in $LABS; do for f in 0 1 2; do for a in ft pft cnn; do echo "train.py A $L$f $a tiny $s"; done; done; done; done; } |
  xargs -P 2 -I{} bash -c 'run {}'
date -u +"%FT%TZ phase3 (setting A tiny) finished" >> results/logs/phases.txt
# phase 4: xtiny FT (B then A)
{ for s in $SEEDS; do for L in $LABS; do echo "train.py B $L ft xtiny $s"; done; done
  for s in $ASEEDS; do for L in $LABS; do for f in 0 1 2; do echo "train.py A $L$f ft xtiny $s"; done; done; done; } |
  xargs -P 2 -I{} bash -c 'run {}'
date -u +"%FT%TZ phase4 (xtiny) finished" >> results/logs/phases.txt
# phase 5 (only if time allows): small, setting B, FT
if [ "${RUN_SMALL:-0}" = "1" ]; then
  NTHREADS=4 $PY code/data.py cache small
  { for s in $SEEDS; do for L in $LABS; do echo "train.py B $L ft small $s"; done; done; } | xargs -P 2 -I{} bash -c 'run {}'
  for s in $SEEDS; do for L in $LABS; do NT=1 run gbm.py B $L $s; done; done   # adds the frozen-small probe
  date -u +"%FT%TZ phase5 (small) finished" >> results/logs/phases.txt
fi
