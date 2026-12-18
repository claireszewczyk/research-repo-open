#!/bin/bash
# Download the pre-registered files from OpenNeuro S3 with size checks. Usage: fetch.sh
B=https://s3.amazonaws.com/openneuro.org
D=DATA_DIR/data
get(){ # key size
  out=$D/raw/$1; mkdir -p $(dirname $out)
  if [ -f $out ] && [ $(stat -c%s $out) -eq $2 ]; then return; fi
  for i in 1 2 3 4; do curl -s -o $out.part $B/$1 && [ $(stat -c%s $out.part) -eq $2 ] && mv $out.part $out && return; sleep $((i*5)); done
  echo "FAILED $1" >&2
}
export -f get; export B D
python3 - <<'PY' > $D/fetch_list.txt
import json,re
sel=json.load(open('DATA_DIR/w2_77/docs/macaque_days.json'))
L=[l.split() for l in open('DATA_DIR/work/ds006890_files.txt')]
for s in sel:
    for k,z in L:
        if f"{s['sub']}/{s['ses']}/" in k and (('task-rest_run-01' in k) or (f"task-{s['task']}_run-01" in k) or 'scans.tsv' in k or 'electrodes.tsv' in k):
            print(k,z)
for ds in ['ds004473','ds004770']:
    for k,z in [l.split() for l in open(f'DATA_DIR/work/{ds}_files.txt')]:
        if '/derivatives/' in k or '/anat/' in k or '/beh/' in k: continue
        if re.search(r'(_ieeg\.edf|_events\.tsv|_channels\.tsv|_electrodes\.tsv|_ieeg\.json|participants\.tsv)$',k): print(k,z)
PY
sort -u $D/fetch_list.txt | awk '{print $1, $2}' | xargs -P 6 -n 2 bash -c 'get "$0" "$1"'
echo FETCH_DONE
