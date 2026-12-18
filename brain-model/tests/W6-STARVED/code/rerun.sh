#!/bin/bash
# One-shot rerun of W6 label-starved sleep with UBMz (CPU only, about 6-8 h on 4 CPUs).
# Needs: python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile pyriemann lightgbm
# and the OpenNeuro key list for ds003768 at DATA_DIR/w6/survey/all_ds003768.txt
# (list s3://openneuro.org/ds003768/ with ?list-type=2&prefix=ds003768/ and keep the <Key> values).
# Helper scripts in this folder: run_builds.sh (one process per recording) and run_3768.sh (one process per
# subject, each run still processed and saved on its own). Set OMP/BLAS threads to 1 for the analysis:
# multi-threaded BLAS made the LR fits ~20x slower here.
set -e
cd "$(dirname "$0")"
P=DATA_DIR/ubenv/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
# HMC shards 0-6 + recordings table from the HF mirror (CC BY 4.0)
$P -c "
from huggingface_hub import hf_hub_download
for f in ['recordings/train-00000-of-00001.parquet']+[f'data/train-{i:05d}-of-00019.parquet' for i in range(7)]:
    hf_hub_download('dronefreak/HMC-Sleep-Staging', f, repo_type='dataset', local_dir='DATA_DIR/data/hmc')"
NTHREADS=2 ./run_builds.sh ds003574 hmc
NTHREADS=2 ./run_3768.sh
$P analyze.py hmc decide
for lab in hmc ds003768 ds003574; do
  PROBES=LR,LGBM NTHREADS=1 $P analyze.py $lab curves
  N_NULL=50 NULL_DRAWS=3 NTHREADS=1 $P analyze.py $lab null LGBM   # primary probe was LGBM (D3)
done
$P stats.py
$P explore_zperson.py   # E1, post hoc

# ---- run_builds.sh ----
# #!/bin/bash
# P=DATA_DIR/ubenv/bin/python
# for lab in "$@"; do
#   for u in $($P build.py $lab list); do
#     $P build.py $lab $u 2>&1 | grep -E '^(saved|exists)|Error|error|assert' | tail -3
#   done
# done
# ---- run_3768.sh ----
# #!/bin/bash
# P=DATA_DIR/ubenv/bin/python
# L=$($P build.py ds003768 list)
# for s in $(echo "$L" | sed 's/__.*//' | sort -u); do
#   $P build.py ds003768 $(echo "$L" | grep "^${s}__") 2>&1 | grep -E '^(saved|exists)|Error|error|assert' | tail -12
# done
