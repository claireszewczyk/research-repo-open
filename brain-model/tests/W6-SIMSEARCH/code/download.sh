#!/bin/bash
# W6 downloads (OpenNeuro S3 + HF HMC mirror). Idempotent.
S=https://s3.amazonaws.com/openneuro.org
D=DATA_DIR/data
get(){ [ -s "$2" ] || { mkdir -p "$(dirname "$2")"; curl -sfL --retry 4 -o "$2.part" "$1" && mv "$2.part" "$2"; }; }
# HMC (HF mirror dronefreak/HMC-Sleep-Staging, CC BY 4.0): first 3 parquet shards
for i in 00000 00001 00002; do get "https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/data/train-$i-of-00019.parquet" $D/hmc/train-$i.parquet; done &
# ds004148 session1, 40 subjects, 5 tasks
( for s in $(seq -w 1 40); do for t in eyesclosed eyesopen mathematic memory music; do for e in eeg.vhdr eeg.vmrk eeg.eeg events.tsv channels.tsv; do
  get $S/ds004148/sub-$s/ses-session1/eeg/sub-${s}_ses-session1_task-${t}_$e $D/ds004148/sub-$s/ses-session1/eeg/sub-${s}_ses-session1_task-${t}_$e; done; done; done ) &
# ds004362 motor imagery L/R fist: runs 4, 8, 12; subjects 001-050
( for s in $(seq -w 1 50); do s3=$(printf %03d $((10#$s))); for r in 4 8 12; do for e in eeg.set events.tsv channels.tsv; do
  get $S/ds004362/sub-$s3/eeg/sub-${s3}_task-motion_run-${r}_$e $D/ds004362/sub-$s3/eeg/sub-${s3}_task-motion_run-${r}_$e; done; done; get $S/ds004362/sub-$s3/eeg/sub-${s3}_electrodes.tsv $D/ds004362/sub-$s3/eeg/sub-${s3}_electrodes.tsv; done ) &
# ds007181 sleep PSG: first 20 subjects that have an eeg/ folder
( n=0; for s in $(seq -w 1 66); do k=$S/ds007181/sub-$s/eeg/sub-${s}_task-sleep_acq-PSG_eeg.edf
  if curl -sfI $k >/dev/null; then for e in eeg.edf events.tsv channels.tsv; do get $S/ds007181/sub-$s/eeg/sub-${s}_task-sleep_acq-PSG_$e $D/ds007181/sub-$s/eeg/sub-${s}_task-sleep_acq-PSG_$e; done; n=$((n+1)); fi
  [ $n -ge 20 ] && break; done ) &
wait; echo DOWNLOADS_DONE
