#!/bin/bash
# usage: bash worker.sh <datadir> <dataset>[:odd|:even] ... ; builds subjects in fresh processes, waits for downloads
HERE=$(dirname "$(readlink -f "$0")"); PY=${PY:-python}; DATA=$1; shift
for spec in "$@"; do
  d=${spec%%:*}; part=${spec#*:}; [ "$part" = "$spec" ] && part=all
  while [ ! -f "$DATA/$d/_manifest.json" ]; do sleep 30; done
  i=0
  for s in $(ls "$DATA/$d" | grep ^sub-); do
    i=$((i+1)); [ "$part" = odd ] && [ $((i%2)) = 0 ] && continue; [ "$part" = even ] && [ $((i%2)) = 1 ] && continue
    out=$($PY "$HERE/build_subject.py" $d $s "$DATA" "$DATA/feat" 2>&1 | grep -E "saved|exists|Error" | tail -2 | tr '\n' ' ')
    echo "$d $s $out"
    [ "$d" = ds004635 ] && [ -f "$DATA/feat/$d/$s.npz" ] && rm -f "$DATA/$d/$s/eeg/"*.set
  done
done
echo WORKER DONE
