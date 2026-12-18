#!/bin/bash
# Download BOAS (ds005555) PSG EDF + events for selected nights; size-checked against S3.
cd DATA_DIR/data/boas
B=https://s3.amazonaws.com/openneuro.org/ds005555
for s in $(cat selected.txt); do
 for f in ${s}_task-Sleep_acq-psg_eeg.edf ${s}_task-Sleep_acq-psg_events.tsv; do
  want=$(curl -sI $B/$s/eeg/$f | awk 'tolower($1)=="content-length:"{print $2}' | tr -d '\r')
  have=$(stat -c %s $f 2>/dev/null || echo 0)
  if [ "$want" != "$have" ]; then curl -s -o $f.part $B/$s/eeg/$f && mv $f.part $f; fi
  have=$(stat -c %s $f 2>/dev/null || echo 0); [ "$want" == "$have" ] || echo "SIZE MISMATCH $f $want $have"
 done
done
echo BOAS_DONE
