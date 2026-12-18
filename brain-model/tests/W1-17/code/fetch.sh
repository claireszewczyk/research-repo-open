#!/bin/bash
# Download D1 (AOMIC-PIOP1 resting physio) and D2 (ds003592 ses-1 rest physio) from OpenNeuro S3, size-checked against the listing.
set -u
OUT=${DATA:-DATA_DIR/data}; L=$OUT/lists; mkdir -p $OUT/raw $L
PY=python; C=$(dirname $0)
$PY $C/s3list.py ds002785/sub- $L/d1_all.tsv physio >/dev/null
$PY $C/s3list.py ds003592/sub- $L/d2_all.tsv physio >/dev/null
grep -E 'task-restingstate_acq-mb3_recording-respcardiac_physio\.(tsv\.gz|json)' $L/d1_all.tsv > $L/d1.tsv
grep -E 'ses-1_task-rest_physio\.(tsv\.gz|json)' $L/d2_all.tsv > $L/d2.tsv
cat $L/d1.tsv $L/d2.tsv | while IFS=$'\t' read k s; do
  f=$OUT/raw/$k; mkdir -p $(dirname $f)
  [ -f $f ] && [ $(stat -c%s $f) = $s ] && continue
  for i in 1 2 3 4; do curl -sf -o $f.part https://s3.amazonaws.com/openneuro.org/$k && [ $(stat -c%s $f.part) = $s ] && mv $f.part $f && break; sleep $i; done
  [ -f $f ] || echo "FAILED $k" >> $OUT/raw/fetch_failures.txt
done
echo FETCHDONE
