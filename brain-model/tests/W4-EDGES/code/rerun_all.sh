#!/bin/bash
# rerun_all.sh: full W4 "sleep at the edges of life" pipeline, resumable at every step.
# 1) venv  2) recording list  3) S3 download  4) per-recording features/embeddings (fresh process each)
# 5) subject-held-out analysis (cached cells)  6) nulls  7) young subsamples  8) summary
set -u
cd DATA_DIR/w4edges
PY=DATA_DIR/ubenv/bin/python
if [ ! -x $PY ]; then python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub; fi
mkdir -p DATA_DIR/data/meta work/emb results/cells
B=https://s3.amazonaws.com/openneuro.org
[ -s DATA_DIR/data/meta/ds005555_participants.tsv ] || curl -s $B/ds005555/participants.tsv -o DATA_DIR/data/meta/ds005555_participants.tsv
[ -s DATA_DIR/data/meta/ds007181_participants.tsv ] || curl -s $B/ds007181/participants.tsv -o DATA_DIR/data/meta/ds007181_participants.tsv
[ -s DATA_DIR/data/meta/ds007181_keys.txt ] || $PY code/s3keys.py ds007181 > DATA_DIR/data/meta/ds007181_keys.txt
[ -s results/recordings.csv ] || $PY code/make_lists.py
# download + build (two workers)
pgrep -f fetch.sh >/dev/null || nohup ./code/fetch.sh > work/fetch.log 2>&1 &
pgrep -f run_build.sh >/dev/null || nohup ./code/run_build.sh > work/build.log 2>&1 &
sleep 3
pgrep -f run_build2.sh >/dev/null || nohup ./code/run_build2.sh > work/build2.log 2>&1 &
need() {  # wait until every npz of a (ds, group) exists
  while true; do
    miss=$(awk -F, -v d=$1 -v g=$2 'NR>1 && $1==d && $5==g {print $1"_"$2".npz"}' results/recordings.csv | while read f; do [ -f work/emb/$f ] || echo $f; done | wc -l)
    [ "$miss" -eq 0 ] && break; sleep 60
  done
}
need ds007181 old; $PY code/analyze.py --groups OLD-Z --part main
need ds005555 old; $PY code/analyze.py --groups OLD-B --part main
$PY code/analyze.py --groups OLD-Z OLD-B --part null
need ds007181 mid; $PY code/analyze.py --groups MID-Z --part main
need ds005555 young; $PY code/analyze.py --groups YOUNG-B --part main
$PY code/analyze.py --groups YOUNG-B --part young_sub
$PY code/summarize.py > results/summary_print.txt
echo RERUN_ALL_DONE
