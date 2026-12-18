#!/bin/bash
# fresh process per subject; prefetch runs ahead in parallel
cd DATA_DIR/w6/code
PY=DATA_DIR/ubenv/bin/python
S3=https://s3.amazonaws.com/openneuro.org
R=DATA_DIR/w6/data/raw
prefetch() {
  for i in $(seq -w 1 19); do s=sub-0$i
    while [ $(du -sm $R 2>/dev/null | cut -f1) -gt 6000 ]; do sleep 20; done
    [ -f DATA_DIR/w6/cache/A/$s/run-20.npz ] && continue
    for r in $(seq -w 1 20); do b=ds004408/$s/eeg/${s}_task-listening_run-${r}_eeg
      mkdir -p $R/$(dirname $b)
      for e in vhdr vmrk eeg; do [ -f $R/$b.$e ] || { curl -s --retry 4 -o $R/$b.$e.part $S3/$b.$e && mv $R/$b.$e.part $R/$b.$e; }; done
    done
  done
  for n in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 20 21 22 24 25 26; do s=HK$(printf %03d $n)
    while [ $(du -sm $R 2>/dev/null | cut -f1) -gt 6000 ]; do sleep 20; done
    b=ds004718/sub-$s/eeg/sub-${s}_task-lppHK_eeg; mkdir -p $R/$(dirname $b)
    for e in set fdt; do [ -f $R/$b.$e ] || { curl -s --retry 4 -o $R/$b.$e.part $S3/$b.$e && mv $R/$b.$e.part $R/$b.$e; }; done
  done
}
prefetch &
for i in $(seq -w 1 19); do $PY extract.py A sub-0$i 2>&1 | grep -v -i -E "warn|notch"; done
for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_B))"); do $PY extract.py B $s 2>&1 | grep -v -i -E "warn|notch"; done
wait
echo ALLDONE
