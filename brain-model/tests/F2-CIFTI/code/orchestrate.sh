#!/bin/bash
# waits for extraction of each dataset, then runs its analysis; then site-ID, UBM-base extraction + analysis, report
cd "$(dirname "$0")/.."
PY="DATA_DIR/ubenv/bin/python -I"
n_done() { ls cache/feat/$1/sub-*.npz 2>/dev/null | grep -vc tmp; }
n_inv() { $PY -c "import json;print(len(json.load(open('results/inventory.json'))['$1']))"; }
n_log() { cut -f1 results/extract_log_$1.tsv 2>/dev/null | sort -u | wc -l; }
for ds in ds001748 ds001242; do
  while [ "$(n_log $ds)" -lt "$(n_inv $ds)" ]; do sleep 60; done
  [ -f results/analysis_$ds.json ] && grep -q runtime_s results/analysis_$ds.json || $PY code/analysis.py $ds > cache/analysis_$ds.log 2>&1
done
$PY code/analysis.py site > cache/analysis_site.log 2>&1
DATASETS=ds000009 MODE=base code/extract_all.sh > cache/extract_base.log 2>&1
$PY code/analysis.py base ds000009 > cache/analysis_base.log 2>&1
$PY code/report.py > cache/report.log 2>&1
echo ORCH_DONE >> cache/report.log
