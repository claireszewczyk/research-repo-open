#!/bin/bash
# waits for the build, retries missing nights once, then runs the whole pre-registered analysis
cd "$(dirname "$0")"
until grep -q BUILD_DONE ../logs/failures.log 2>/dev/null; do sleep 60; done
while pgrep -f "build.py ds005207 sub-026" >/dev/null; do sleep 30; done
./run_build.sh   # resumable: only rebuilds nights still missing
PY=DATA_DIR/ubenv/bin/python
$PY analyze.py fit  > ../logs/fit.log 2>&1
$PY analyze.py null > ../logs/null.log 2>&1
$PY analyze.py xlab > ../logs/xlab.log 2>&1
$PY analyze.py boot > ../logs/boot.log 2>&1
echo ANALYSIS_DONE >> ../logs/failures.log
