#!/usr/bin/env bash
# One-shot rerun of W6 music-listening matching (CPU only, about 8-10 h on 4 CPUs).
# Needs: python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn \
#        scipy pandas pyarrow h5py huggingface_hub soundfile librosa pyriemann lightgbm transformers
set -euo pipefail
PY=DATA_DIR/ubenv/bin/python; C=$(cd "$(dirname "$0")" && pwd); D=DATA_DIR/w6data/ds003774
B=https://s3.amazonaws.com/openneuro.org/ds003774
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NTH=1
mkdir -p $D/ses $D/audio DATA_DIR/w6data/cache DATA_DIR/w6data/ds002721
# 1. data (OpenNeuro S3, CC0)
for k in $(seq 1 12); do curl -sf -o $D/audio/$k.wav "$B/Code/ESongs/$k.esh.wav"; done
for s in $(seq -w 1 20); do for k in $(seq 1 12); do kk=$(printf %02d $k)
  [ -f $D/ses/sub-0${s}_song-$kk.set ] || curl -sf -o $D/ses/sub-0${s}_song-$kk.set "$B/sub-0$s/ses-$kk/eeg/sub-0${s}_ses-${kk}_task-MusicListening_run-${k}_eeg.set"; done; done
# 2. label-free preprocessing, audio features, embeddings (fresh process per participant)
for s in $(seq -w 1 20); do $PY $C/prep.py sub-0$s; done
$PY $C/audio.py fast; NTH=2 $PY $C/audio.py ast
for size in base small; do for perm in none 7; do for s in $(seq -w 1 20); do UBM_THREADS=4 $PY $C/embed.py sub-0$s $size $perm; done; done; done
for s in $(seq -w 1 20); do UBM_THREADS=4 $PY $C/embed.py sub-0$s base none ft; done   # K3b
# 3. T1 sweeps, selection, nulls, full CV; T2; kills
ARMS="trf:lr hand:lr handz:lr hand:gbm handz:gbm"
for a in ubm_small_mean ubm_base_mean ubm_small_t4 ubm_base_t4 ubmz_small_mean ubmz_base_mean ubm_base_mean+handz; do
  for c in lr gbm; do ARMS="$ARMS $a:$c perm_$a:$c"; done; done
$PY $C/t1.py sweep $ARMS
$PY $C/t1.py select
for d in "A->B" "B->A"; do $PY $C/t1.py null "$d" 0 200; done
$PY $C/t2.py run; $PY $C/t2.py null 0 200
$PY $C/kills.py
# 4. exploratory second dataset (ds002721): fetch the runs listed by `ds2.py list`, then prep + cls
mkdir -p DATA_DIR/w6data/ds002721_events
for s in $(seq -w 1 31); do for r in 1 2 3 4 5 6; do curl -sf -o DATA_DIR/w6data/ds002721_events/sub-${s}_run$r.tsv \
  https://s3.amazonaws.com/openneuro.org/ds002721/sub-$s/eeg/sub-${s}_task-run${r}_events.tsv || true; done; done
$PY $C/ds2.py list > DATA_DIR/w6data/ds2_list.txt
while read s r; do curl -sf -o DATA_DIR/w6data/ds002721/${s}_task-run${r}_eeg.edf \
  https://s3.amazonaws.com/openneuro.org/ds002721/$s/eeg/${s}_task-run${r}_eeg.edf; $PY $C/ds2.py prep $s $r; done < DATA_DIR/w6data/ds2_list.txt
$PY $C/ds2.py cls
$PY $C/summarise.py
