#!/bin/bash
# Reruns everything for idea #85. Assumes venv at DATA_DIR/ubenv (see README).
# Stage 1: fetch (S3 listing -> size-checked downloads). Stage 2: per-recording builds
# (fresh process each, atomic writes, skip if done). Stage 3: analysis + figures.
set -u
CODE=$(cd "$(dirname "$0")" && pwd); PY=python
export DATA=${DATA:-DATA_DIR/data} WORK=${WORK:-DATA_DIR/data/work} RES=${RES:-$CODE/../results} NTHREADS=${NTHREADS:-2}
mkdir -p $DATA $WORK $RES
if [ "${SKIP_FETCH:-0}" != 1 ]; then
  for d in ds005207 ds004541 ds005620; do mkdir -p $DATA/$d; done
  ( cd $DATA/ds005207 && python3 $CODE/s3list.py ds005207/sub- | grep -E 'PSG_eeg\.(set|fdt)|PSGScoring_events.tsv|PSG_channels' | $CODE/fetch.sh )
  ( cd $DATA/ds004541 && python3 $CODE/s3list.py ds004541/sub- | grep -E 'ses-01/eeg/.*(eeg.edf|channels.tsv|events.tsv)' | grep -v sub-11 | $CODE/fetch.sh )
  ( cd $DATA/ds005620 && python3 $CODE/s3list.py ds005620/sub- | grep -E 'task-(awake_acq-EC|sed_acq-rest_run-[123])_(eeg\.(eeg|vhdr|vmrk)|channels\.tsv)' | grep -v sub-1037 | $CODE/fetch.sh )
fi
build() { # kind sub donefile
  [ -f "$WORK/$3" ] && return 0
  $PY $CODE/build85.py $1 $2 > $WORK/log_$1_$2.txt 2>&1 || echo "BUILD FAIL $1 $2"
}
streamA() { for f in $DATA/ds005207/sub-*acq-PSG_eeg.set; do s=$(basename $f | cut -d_ -f1); build psg $s psg_${s}_meta.json; done; }
streamB() { for f in $DATA/ds004541/sub-*_eeg.edf; do s=$(basename $f | cut -d_ -f1); build an $s an_${s}_meta.json; done
            while [ -f $DATA/ds005620/fetch.log ] && ! grep -q DONE $DATA/ds005620/fetch.log; do sleep 30; done
            for s in $(ls $DATA/ds005620/*_eeg.vhdr | xargs -n1 basename | cut -d_ -f1 | sort -u); do build sd $s sd_${s}_meta.json; done; }
streamA & streamB & wait
$PY $CODE/analysis85.py --nnull ${NNULL:-200} --njobs 3 > $RES/analysis_log.txt 2>&1
$PY $CODE/figures85.py >> $RES/analysis_log.txt 2>&1 || true
$PY $CODE/explore85.py >> $RES/analysis_log.txt 2>&1 || true
echo ALLDONE
