#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
OUT=${1:-DATA_DIR/data/out1787}
mkdir -p $OUT
for s in $(seq -f "%03g" 1 24); do
  for ses in $(curl -s "https://s3.amazonaws.com/openneuro.org?list-type=2&prefix=ds001787/sub-$s/" | grep -oE 'ses-0[0-9]' | sort -u | sed 's/ses-//'); do echo "sub-$s $ses"; done
done | xargs -P 1 -n 2 sh -c 'NTHREADS=2 python '"$(dirname $0)"'/build1787.py $0 $1 '"$OUT"' 2>&1 | grep -E "^sub|Error|error" || true'
