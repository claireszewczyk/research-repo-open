#!/bin/bash
# usage: fetch_extract.sh <ds> <s3 key stem without _eeg.ext, e.g. ds002094/sub-728/eeg/sub-728_task-tmseeg1> <kind>
set -u
ds=$1; stem=$2; kind=$3
R=DATA_DIR/r380; S=https://s3.amazonaws.com/openneuro.org
base=$(basename $stem); out=$R/data/npz/$ds/$base.npz
[ -s $out ] && { echo "skip $base"; exit 0; }
mkdir -p $R/data/npz/$ds $R/logs; tmp=$R/data/raw/$base; rm -rf $tmp; mkdir -p $tmp
case $ds in
 ds002094) exts="eeg.vhdr eeg.vmrk eeg.eeg"; hdr=$tmp/${base}_eeg.vhdr;;
 ds008037) exts="eeg.set eeg.fdt"; hdr=$tmp/${base}_eeg.set;;
 ds005555) exts="eeg.edf"; hdr=$tmp/${base}_eeg.edf;;
esac
ev=$tmp/${base}_events.tsv
for e in $exts events.tsv; do
  for try in 1 2 3 4; do curl -sf --retry 3 -o $tmp/${base}_$e $S/${stem}_$e && break; sleep $((try*5)); done
done
DATA_DIR/r380/venv/bin/python -I $R/code/extract_run.py $ds $hdr $ev $out.tmp.npz $kind > $R/logs/$base.json 2> $R/logs/$base.err && mv $out.tmp.npz $out && echo "ok $base" || echo "FAIL $base"
rm -rf $tmp
