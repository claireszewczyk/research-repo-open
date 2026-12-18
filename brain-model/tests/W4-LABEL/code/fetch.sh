#!/bin/bash
# fetch.sh <task>: download every file in meta/files_<task>.tsv from OpenNeuro S3 into DATA_DIR/data, size-checked, atomic.
T=$1; B=https://s3.amazonaws.com/openneuro.org; D=DATA_DIR/data
fetch1() { k=$1; s=$2; f=$D/$k; mkdir -p "$(dirname "$f")"
  if [ -f "$f" ] && [ "$(stat -c %s "$f")" = "$s" ]; then return; fi
  for i in 1 2 3 4; do curl -sf -o "$f.part" "$B/$k" && [ "$(stat -c %s "$f.part")" = "$s" ] && mv "$f.part" "$f" && return; sleep $((i*5)); done
  echo "FAIL $k" >> $D/fetch_fail_$T.log; }
export -f fetch1; export B D T
cd "$(dirname "$0")/.." 2>/dev/null; awk -F'\t' '{print $1" "$2}' meta/files_$T.tsv | xargs -P 6 -n 2 bash -c 'fetch1 "$0" "$1"'
echo "done $T $(date)"
