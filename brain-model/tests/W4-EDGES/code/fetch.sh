#!/bin/bash
# fetch.sh: download the PSG EDF + events + channels for every recording in results/recordings.csv (S3 only).
B=https://s3.amazonaws.com/openneuro.org
D=DATA_DIR/data/raw
tail -n +2 DATA_DIR/w4edges/results/recordings.csv | while IFS=, read ds sub person age group; do
  if [ "$ds" = ds005555 ]; then stem="$sub/eeg/${sub}_task-Sleep_acq-psg"; else stem="$sub/eeg/${sub}_task-sleep_acq-PSG"; fi
  for suf in _events.tsv _channels.tsv _eeg.edf; do
    out="$D/$ds/$stem$suf"; mkdir -p "$(dirname "$out")"
    [ -s "$out" ] && continue
    for try in 1 2 3 4; do curl -sf --retry 3 -o "$out.part" "$B/$ds/$stem$suf" && mv "$out.part" "$out" && break; sleep $((try*5)); done
  done
  echo "fetched $ds $sub"
done
echo ALLDONE
