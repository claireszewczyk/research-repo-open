#!/bin/bash
# One fresh process per recording unit, 3 in parallel. Skips units already built.
cd DATA_DIR/w2_77; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=python
units(){
  for s in sub-1 sub-2 sub-5 sub-6 sub-9 sub-10 sub-11 sub-12; do echo "ohsu $s"; done
  for i in 01 02 03 04 05 06 07 08 09 10; do echo "wsu sub-$i"; done
  python3 -c "
import json
for s in json.load(open('docs/macaque_days.json')): print('mac',s['sub'],s['ses'],s['task'])"
}
run(){ set -- $1; case $1 in mac) u=mac_$2_$3_$4;; *) u=$1_$2;; esac
  [ -f DATA_DIR/data/w2work/$u.npz ] && return
  $PY code/build.py "$@" 2>&1 | grep -v -i -E "warning|notch|quota|IP address" >> DATA_DIR/data/w2work/build.log
}
export -f run; export PY
units | xargs -P 3 -I{} bash -c 'run "{}"'
echo BUILD_DONE >> DATA_DIR/data/w2work/build.log
