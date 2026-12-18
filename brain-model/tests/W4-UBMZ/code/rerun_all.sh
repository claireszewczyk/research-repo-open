#!/bin/bash
# One rerun script for W4 UBMz sleep confirmation. CPU only, ~3 h on 4 CPU / 16 GB.
# 1) env:  python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub threadpoolctl
# 2) data lists (S3 only):
set -e
cd "$(dirname "$0")"; mkdir -p ../meta ../logs
for ds in ds007181 ds005207; do
  python3 -I s3list.py $ds > ../meta/s3_$ds.tsv
  DATA_DIR/ubenv/bin/python build.py $ds list > ../meta/units_$ds.txt
done
# 3) features: one fresh process per night, resumable, atomic (downloads deleted after each night)
./run_build.sh
# 4) analysis: fits (all arms x z-source x N), 200-rep shuffled null, bonus cross-lab, bootstrap + verdict
PY=DATA_DIR/ubenv/bin/python
$PY analyze.py fit; $PY analyze.py null; $PY analyze.py xlab; $PY analyze.py boot
$PY make_tables.py
# dry run of the analysis without real data:  $PY analyze.py fit --dry && $PY analyze.py null --dry && $PY analyze.py boot --dry
