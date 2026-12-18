#!/bin/bash
# One script that reruns idea #30 end to end (CPU only, ~20 min after downloads).
# Setup once:  python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas matplotlib pyarrow
set -e
C=$(cd "$(dirname "$0")" && pwd); PY=python
D=${DATA:-DATA_DIR/data}; R=$C/../results
mkdir -p $D/hust $D/aalborg $D/win $D/feat $D/synth/win $D/synth/feat
# 0. dry run on synthetic data (same code path, NNULL=3)
$PY $C/build_windows.py synth $D/synth/win > /dev/null
$C/embed_all.sh $D/synth/win $D/synth/feat
$PY $C/analysis.py $D/synth/feat $D/synth/results 3 50
# 1. data (Hugging Face; HUST full zip, Aalborg RPT files by HTTP range)
[ -f $D/hust/our_data.zip ] || curl -sL -o $D/hust/our_data.zip https://huggingface.co/datasets/bsebench-org/hust-lfp-health-2022-raw/resolve/main/raw/our_data.zip
test "$(stat -c %s $D/hust/our_data.zip)" = "1188136932"
python3 -I $C/fetch_aalborg.py $D/aalborg
# 2. windows (fresh process per HUST cell; cell 1-1 excluded)
$C/build_all.sh
# 3. embeddings (UBM, PERM0-2, HAND, RAW) for every lab x variant
$C/embed_all.sh $D/win $D/feat
# 4. pre-registered analysis: probes, Holm, bootstrap, 200-rep null, kill tests
$PY $C/analysis.py $D/feat $R 200 2000
$PY $C/figures.py $R $C/../figures || true
