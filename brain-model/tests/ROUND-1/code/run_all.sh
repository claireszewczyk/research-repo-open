#!/bin/bash
# idempotent: re-run after any container restart; finished parts are skipped
cd DATA_DIR/ubm-discovery/code
[ -f ../results/exp1_plants.json ] || python exp1_plants.py >> ../results/exp1_log.txt 2>&1
[ -f ../results/exp3_seizure_volcano.json ] || python exp3_seizure_volcano.py >> ../results/exp3_log.txt 2>&1
echo done > ../results/run_all.done
