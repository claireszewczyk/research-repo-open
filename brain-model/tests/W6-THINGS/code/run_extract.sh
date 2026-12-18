#!/bin/bash
# Fresh process per subject x arm. Interleave halves so partial results stay balanced.
PY=DATA_DIR/ubenv/bin/python
D=$(dirname "$0")
ORDER="02 03 04 05 07 08 09 10 11 12 13 14 15 16 17 19 20 21 22 24"
for s in $ORDER; do
  $PY $D/extract.py $s hand
  $PY $D/extract.py $s ubm base real
  $PY $D/extract.py $s ubm base perm
  $PY $D/extract.py $s ubm small real
  $PY $D/extract.py $s ubm small perm
done
for s in $ORDER; do $PY $D/extract.py $s ubm base real eog; done
echo ALLDONE
