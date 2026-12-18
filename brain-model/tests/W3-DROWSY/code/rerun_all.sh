#!/bin/bash
# W3 drowsy driving: one script that reruns everything from scratch (CPU only, ~3-4 h on 4 CPU / 16 GB).
# Every step writes atomically and skips finished outputs, so it can be restarted after a crash.
set -eu
cd "$(dirname "$0")/.."
ROOT=$PWD; P=DATA_DIR/ubenv/bin/python
# 0. environment (once)
[ -x $P ] || { python3 -m venv DATA_DIR/ubenv && DATA_DIR/ubenv/bin/pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub; }
mkdir -p DATA_DIR/data/s3list DATA_DIR/data/meta/ds004120 DATA_DIR/data/meta/ds004118 DATA_DIR/data/meta/ds004121 logs
S3=https://s3.amazonaws.com/openneuro.org
# 1. S3 listings + label files (events.tsv, channels.tsv, participants.tsv)
for d in ds004120 ds004121 ds004118 ds005555; do
  [ -s DATA_DIR/data/s3list/$d.txt ] || python3 code/s3ls.py $d > DATA_DIR/data/s3list/$d.txt; done
for d in ds004120 ds004118 ds004121; do curl -s $S3/$d/participants.tsv > DATA_DIR/data/meta/$d/participants.tsv; done
curl -s $S3/ds005555/participants.tsv > DATA_DIR/data/meta/ds005555_participants.tsv
grep -E '_(events|channels)\.tsv$' DATA_DIR/data/s3list/ds004120.txt | awk '{print $2}' | xargs -P 16 -I{} sh -c 'f=DATA_DIR/data/meta/$(echo {} | sed "s#/#__#g"); [ -s "$f" ] || curl -s -o "$f" '$S3'/{}'
for d in ds004118 ds004121; do grep -E '_events\.tsv$' DATA_DIR/data/s3list/$d.txt | awk '{print $2}' | xargs -P 16 -I{} sh -c 'f=DATA_DIR/data/meta/'$d'/$(basename {}); [ -s "$f" ] || curl -s -o "$f" '$S3'/{}'; done
# 2. label survey + pre-registered seeded draw
python3 code/label_survey.py "DATA_DIR/data/meta/ds004120__*_events.tsv" results/label_survey_ds004120.json > /dev/null
python3 code/label_survey.py "DATA_DIR/data/meta/ds004121/*_events.tsv" results/label_survey_ds004121.json > /dev/null
python3 code/label_survey.py "DATA_DIR/data/meta/ds004118/*_events.tsv" results/label_survey_ds004118.json > /dev/null
python3 code/selection.py > /dev/null
python3 - <<'EOF'
import json
s = json.load(open('results/selection.json'))
with open('results/manifest.tsv', 'w') as f:
    for grp in ('primary', 'second'):
        for r in s[grp]:
            f.write('\t'.join([grp, r['key'].split('/')[0], r['key'], r['rid'], str(r['bytes']), r['events']]) + '\n')
EOF
# 3. download -> flat screen -> windows -> 6 embedding arms, one fresh process per step, 2 recordings at a time
rm -rf logs/lock_*
code/run_build.sh results/manifest.tsv
# 4. BOAS sleep probe (20 people), then train it
for s in $(cat results/boas_subjects.txt); do UBM_THREADS=2 $P code/build_boas.py $s >> logs/boas.log 2>&1; done
$P code/train_probe.py
# 5. analysis (primary, kill tests, within-driver, 200-rep shuffled null in 4 shards) + second dataset
for k in 0 1 2 3; do OMP_NUM_THREADS=1 $P code/null_shard.py $k 4 50 & done; wait
OMP_NUM_THREADS=4 $P code/analysis.py --nnull 0
$P code/merge_null.py
$P code/second.py
$P code/exploratory.py || true
$P code/summarise.py
