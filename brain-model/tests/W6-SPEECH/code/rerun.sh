#!/bin/bash
# W6 heard-speech segment matching: one-shot rerun (CPU only, about 6-8 h on 4 cores).
# Data: OpenNeuro S3 ds004408 (CC0) and ds004718 (CC0); facebook/wav2vec2-base and facebook/universal-brain-{small,base} from Hugging Face.
set -e
python3 -m venv DATA_DIR/ubenv
DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile pyriemann lightgbm transformers
W=DATA_DIR/w6; mkdir -p $W/{data/ds004408/stimuli,data/ds004718/{stimuli,annotation},cache,results,logs}
S3=https://s3.amazonaws.com/openneuro.org
cd $W/data/ds004408/stimuli && for i in $(seq -w 1 20); do for e in wav TextGrid; do curl -s -o audio$i.$e $S3/ds004408/stimuli/audio$i.$e; done; done
cd $W/data/ds004718 && curl -s -o annotation/trig.xlsx $S3/ds004718/sourcedata/annotation/EEG_trigger_and_sentence_number.xlsx
curl -s "$S3?prefix=ds004718/sourcedata/stimuli/&max-keys=1000" | grep -oE '<Key>[^<]+' | sed 's/<Key>//' | grep "\.wav$" | while read k; do
  p=$(basename "$(dirname "$k")" | tr ' ' '_'); mkdir -p stimuli/$p; curl -s -o "stimuli/$p/$(basename "$k")" "$S3/$(echo "$k" | sed 's/ /%20/g')"; done
cd $W/code
PY=DATA_DIR/ubenv/bin/python
$PY speech_feats.py A && $PY speech_feats.py B
./run_extract.sh                                   # per-subject EEG -> HAND series + UBM/PERM tokens (fresh process each)
OMP_NUM_THREADS=1 ./run_stage1_pool.sh             # all arms per subject (validation-tuned ridge, test, shifted null)
$PY stage2.py select                               # best arms chosen on validation only
for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_A))"); do $PY stage2.py kills A $s; done
for s in $($PY -c "import analyze; print(' '.join(analyze.SUBS_B))"); do $PY stage2.py kills B $s; done
$PY stage2.py cross A; $PY stage2.py cross B
$PY stage2.py report                               # results/summary.json, results/per_subject_arms.csv
