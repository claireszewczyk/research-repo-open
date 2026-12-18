#!/bin/bash
# Build per-subject npz files, one fresh Python process per subject, NPAR in parallel. Skips finished subjects.
# Usage: build_all.sh <dataset_tag> <raw_dir_with_physio> <work_dir> <glob_suffix> [--light]
TAG=$1; RAW=$2; WORK=$3; SUF=$4; LIGHT=${5:-}
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 UBM_THREADS=1
PY=python; C=$(cd $(dirname $0); pwd); NPAR=${NPAR:-4}
mkdir -p $WORK
find $RAW -name "*$SUF" | sort | while read f; do
  sub=$(basename $f | cut -d_ -f1); js=${f%.tsv.gz}.json
  [ -f $WORK/$sub.npz ] && continue
  echo "$f $js $WORK/$sub.npz"
done | xargs -P $NPAR -L 1 bash -c 'O=$2; $0 '$C'/build_subject.py '$TAG' $1 $2 $3 '$LIGHT' > ${3%.npz}.log 2>&1 || echo "FAIL $1"' $PY
echo BUILDDONE $(ls $WORK/*.npz | wc -l)
