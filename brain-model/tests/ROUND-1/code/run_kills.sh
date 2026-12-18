#!/bin/bash
# waits for kills_analysis, then runs K7 and the second site, skipping finished outputs
cd DATA_DIR/ubm-discovery/code
until grep -q -E "ALL DONE|Traceback" ../results/kills_part1_log.txt; do sleep 20; done
[ -f ../results/kills_K7_synthpop.json ] || python kills_synthpop.py > ../results/kills_K7_log.txt 2>&1
[ -f ../results/site2_phyclops_scores.npz ] || python site2_analysis.py > ../results/site2_log.txt 2>&1
echo FINISHED > ../results/kills_run.done
