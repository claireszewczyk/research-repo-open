#!/usr/bin/env bash
# One-shot rerun of W2 #4 (orca ecotypes through UBM). CPU only, ~1.5 h on 4 CPUs / 16 GB.
# usage: bash code/run_all.sh [DATA_DIR]   (needs huggingface.co reachable; DORI is CC BY-NC-SA: non-commercial)
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd); DATA=${1:-DATA_DIR/data}; PY=${PY:-python}
export ORCA_DATA=$DATA ORCA_RES=$HERE/results HF_HUB_DISABLE_PROGRESS_BARS=1
[ -x "$PY" ] || { python3 -m venv DATA_DIR/ubenv; pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile librosa; }
mkdir -p $DATA/meta $DATA/feat $DATA/emb $HERE/logs
B=https://huggingface.co/datasets
for f in annotations.train.csv annotations.valid.csv annotations.test.csv; do curl -sL -o $DATA/meta/dclde_$f $B/ivangtorre/dclde2027-cuts/resolve/main/$f; done
curl -sL -o $DATA/meta/dori_DORI.csv $B/DORI-SRKW/DORI-Orcasound/resolve/main/DORI.csv
$PY - "$DATA/meta" <<'P'
import json, re, sys, urllib.request
url = "https://huggingface.co/api/datasets/DORI-SRKW/DORI-Orcasound/tree/main/data?recursive=true&limit=1000"; fs = []
while url:
    r = urllib.request.urlopen(url); fs += json.load(r)
    m = re.search(r'<([^>]+)>;\s*rel="next"', r.headers.get('Link', '') or ''); url = m.group(1) if m else None
json.dump([x for x in fs if x['type'] == 'file'], open(sys.argv[1] + '/dori_files.json', 'w'))
P
$PY $HERE/code/select.py $DATA/meta $HERE/results
$PY $HERE/code/fetch.py ivangtorre/dclde2027-cuts $HERE/results/dclde_sample.csv repo_path $DATA/dclde 16
$PY $HERE/code/fetch.py DORI-SRKW/DORI-Orcasound $HERE/results/dori_segments.csv repo_path $DATA/dori 8
seq 0 11 | xargs -P 4 -I{} $PY $HERE/code/build_features.py dclde $HERE/results/dclde_sample.csv {} 12 $DATA/feat $DATA/dclde
seq 0 11 | xargs -P 4 -I{} $PY $HERE/code/build_features.py dori $HERE/results/dori_segments.csv {} 12 $DATA/feat $DATA/dori
# encoders ONE AT A TIME (parallel encoders thrash 4 CPUs)
for a in real perm7 perm8 perm9 scr_real; do $PY $HERE/code/embed.py $DATA/feat dclde $a $DATA/emb; done
for a in real perm7; do $PY $HERE/code/embed.py $DATA/feat dori $a $DATA/emb; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for a in UBM PERM7 PERM8 PERM9 HAND HAND_full UBM_full UBM+HAND TWIN UBMSCR; do echo $a; done | xargs -P 3 -I{} $PY $HERE/code/analysis.py lopo {}
for a in UBM PERM7 HAND; do echo $a; done | xargs -P 3 -I{} $PY $HERE/code/analysis.py null {} 200
OMP_NUM_THREADS=2 $PY $HERE/code/analysis.py summary
