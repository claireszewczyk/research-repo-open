#!/bin/bash
# One-command rerun of P-A MEG side (CPU only, ~10-14 h on 4 CPUs / 16 GB; ~80 GB transient download, files deleted after use).
set -euo pipefail
export PA_ROOT=${PA_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}
cd "$PA_ROOT"; mkdir -p results feat data logs
[ -d "$HOME/ubenv" ] || { python3 -m venv "$HOME/ubenv"; "$HOME/ubenv/bin/pip" install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub pyriemann; }
PY="$HOME/ubenv/bin/python"
$PY -I code/plan.py                 # trial plan from events.tsv (OpenNeuro S3)
$PY -I code/run_extract_all.py      # resumable: downloads, one fresh process per file, deletes raw after
for ds in ds000117 ds006012; do $PY -I code/analyze.py $ds --stages main,null,kills,secondary; done
$PY -I code/verdict.py
