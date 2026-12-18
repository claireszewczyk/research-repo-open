#!/bin/bash
# One recording end to end, each step a fresh process; resumable (every step skips finished outputs).
# usage: run_one.sh <group> <dataset> <s3key> <rec_id> <bytes> <events.tsv>
set -u
P=DATA_DIR/ubenv/bin/python; C=DATA_DIR/w3drowsy/code; L=DATA_DIR/w3drowsy/logs
grp=$1; ds=$2; key=$3; rid=$4; bytes=$5; ev=$6
mkdir $L/lock_$rid 2>/dev/null || exit 0   # another worker owns this recording
export UBM_THREADS=${UBM_THREADS:-2} OMP_NUM_THREADS=${UBM_THREADS:-2} HF_HUB_DISABLE_PROGRESS_BARS=1
$P $C/build_rec.py $ds $key $rid $bytes >> $L/build_$rid.log 2>&1 || { echo "FAIL build $rid" >> $L/failures.log; exit 1; }
$P -c "import json,numpy as np,sys; i=json.loads(str(np.load('DATA_DIR/data/w3rec/$rid.npz')['info'])); sys.exit(0 if (not i['file_flat'] and len(i['targets'])>=15 and min(i['eog_std'][2:])>0.5 and min(i['veh_std'][:2])>1e-4) else 3)" \
  || { echo "SCREENFAIL $rid" >> $L/failures.log; exit 3; }
$P $C/build_win.py $rid $ev >> $L/win_$rid.log 2>&1 || { echo "FAIL win $rid" >> $L/failures.log; exit 1; }
for arm in ${ARMS:-small base small_perm base_perm small_reg small_sleep6}; do
  $P $C/embed_rec.py $rid $arm >> $L/emb_$rid.log 2>&1 || echo "FAIL emb $rid $arm" >> $L/failures.log
done
echo "DONE $rid" >> $L/done.log
