#!/bin/bash
# Stream all pre-registered years; embed each windowed year in a fresh process while the next downloads.
R=DATA_DIR/bbretest; PY=python
for ny in "nc 2010" "nc 2011" "sc 2011" "nc 2014" "sc 2009" "nc 2021"; do
  set -- $ny; NET=$(echo $1 | tr a-z A-Z)
  bash $R/code/run_year.sh $1 $2
  wait   # one embed at a time
  ( $PY $R/code/embed.py $R/data_win/win_${NET}_$2.npz $R/data_feats/feat_${NET}_$2.npz 4 2>&1 | grep -v -E "INFO|Warn|warn" ; echo "$(date -u +%T) embedded $1 $2" ) &
done
wait
echo ALLDONE
