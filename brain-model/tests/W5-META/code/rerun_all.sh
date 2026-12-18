#!/bin/bash
# rerun_all.sh: the one rerun script for W5 within-lab sleep meta-analysis. Resumable at every step.
# Needs: ~25 GB free disk while building (downloads are deleted per night; HMC parquet shards are kept, ~16 GB),
#        4 CPUs, ~3-4 h build + ~1.5 h analysis.
set -e
cd DATA_DIR
[ -x ubenv/bin/python ] || { python3 -m venv ubenv; ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub matplotlib lightgbm; }
W=DATA_DIR/w5m; mkdir -p $W/meta $W/logs $W/results
# 1. S3 listings and the fixed seeded night order (identical to the hashed meta/order_*.txt)
for d in ds005555 ds007181 ds005207 ds005185; do [ -s $W/meta/s3_$d.tsv ] || ubenv/bin/python -I $W/code/s3list.py $d > $W/meta/s3_$d.tsv; done
ubenv/bin/python -c "from huggingface_hub import hf_hub_download as d; d('dronefreak/HMC-Sleep-Staging','recordings/train-00000-of-00001.parquet',repo_type='dataset',local_dir='DATA_DIR/data/hmc')"
[ -s $W/meta/order_HMC.txt ] || ubenv/bin/python -I $W/code/make_lists.py
sha256sum -c <(grep "meta/order_" $W/docs/00_hashes.txt | sed "s#meta/#$W/meta/#")
# 2. features: one fresh process per night (two workers)
NTHREADS=2 $W/code/run_build.sh EESM19 SURREY > $W/logs/worker1.log 2>&1 &
NTHREADS=2 $W/code/run_build.sh HMC ZAN BOAS > $W/logs/worker2.log 2>&1 &
wait
# 3. LR arms, GBM arms, 200-rep shuffled-label null (4 x 50 reps per lab), stats + forest plot
NTHREADS=4 ubenv/bin/python -I $W/code/analyze.py --part fits
NTHREADS=4 ubenv/bin/python -I $W/code/analyze.py --part gbm
for s in 0 50 100 150; do OMP_NUM_THREADS=1 ubenv/bin/python -I $W/code/analyze.py --part null --reps 50 --start $s & done; wait
ubenv/bin/python -I $W/code/stats.py
ubenv/bin/python -I $W/code/make_tables.py
