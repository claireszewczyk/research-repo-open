#!/bin/bash
export WORK=${WORK:-DATA_DIR/data/w3work} PYTHONWARNINGS=ignore
cd "$(dirname "$0")/.."; PY=DATA_DIR/ubenv/bin/python
$PY code/analysis.py results/results.json --nnull 200 --resume > logs/analysis.log 2>&1
$PY code/summarise.py results/results.json > results/summary.md 2> logs/summarise.err
echo FINISH_DONE >> logs/analysis.log
