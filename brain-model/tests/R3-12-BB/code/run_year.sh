#!/bin/bash
# Usage: run_year.sh <nc|sc> <year>. Download one year file, window it (fresh process), delete it.
set -u
net=$1; y=$2; NET=$(echo $net | tr a-z A-Z)
R=DATA_DIR/bbretest; PY=python
mkdir -p $R/dl/$net$y
f=$R/dl/$net$y/$y.h5
url=https://huggingface.co/datasets/AI4EPS/quakeflow_$net/resolve/main/waveform_h5/$y.h5
for i in 1 2 3 4 5 6; do
  curl -sSL --fail -C - --retry 5 --retry-delay 10 -o $f "$url" && break
  echo "retry $i"; sleep $((i*20))
done
echo "$(date -u +%T) downloaded $net $y $(stat -c %s $f)"
$PY -I $R/code/extract.py $f $NET $R/data_win/win_${NET}_$y.npz && rm -f $f && rmdir $R/dl/$net$y
echo "$(date -u +%T) windowed $net $y"
