#!/usr/bin/env bash
# One-shot rerun of W2-1 (reef soundscapes through UBM). CPU only, ~3 h on 4 CPUs, ~75 GB streamed (audio deleted as it goes).
# Run from the project root (the folder that holds code/ docs/ results/).
set -euo pipefail
python3 -m venv ubenv
ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile scikit-maad pylance
PY=ubenv/bin/python
mkdir -p work DATA_DIR/dl/marrs DATA_DIR/dl/surf DATA_DIR/dl/moreton
$PY code/scan_footer.py work/shard_footer.csv          # metadata only: parquet footers (row-group filename min/max)
$PY code/select_shards.py work/shard_footer.csv        # pre-registered shard rule -> work/selected_shards.csv (compare with docs/selected_shards.csv)
$PY code/select_clips.py                               # filename pre-pass, K-int checks, strict date+hour / hour-only clip selection
$PY - <<'PY'
import pandas as pd
c = pd.read_csv("work/clips_selected.csv")
def primary(r):
    if r.country == "indonesia": return r.set == "hour_only"          # D1 fallback (pre-registered rule)
    if r.country == "mexico" and r.cls == "R": return r.set == "hour_only"   # D2
    return r.set == "date_hour"
c["primary"] = c.apply(primary, axis=1)
open("work/primary_filenames.txt", "w").write("\n".join(c[c.primary].drop_duplicates("filename").filename))
c.to_csv("work/clips_selected_flagged.csv", index=False)
PY
$PY code/run_moreton.py
$PY code/run_surf.py
( $PY code/run_marrs.py 3; touch work/EXTRACT_DONE ) &
$PY code/run_embed.py ubm,perm,pr,routeA &
$PY code/run_embed.py ubm,perm,pr,routeA &
wait
OMP_NUM_THREADS=1 NPROC=3 $PY code/analysis.py 1000
