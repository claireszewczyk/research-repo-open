#!/bin/bash
# Reruns #89 end to end on a fresh machine (CPU only). About 2-3 h on 4 CPUs / 16 GB.
# Needs: anonymous HTTPS to s3.amazonaws.com/openneuro.org and huggingface.co (UBM weights).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
[ -x python ] || { python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas matplotlib eeglabio pymatreader; }
PY=python
mkdir -p DATA_DIR/data/meta DATA_DIR/data/boas DATA_DIR/work/cache
# 1. condition table for ds004572 (order, true/sham, label, depth, authors' CZ alpha) - no free text kept
curl -s -o DATA_DIR/data/meta/PLB_HYP_data_MASTER.csv https://s3.amazonaws.com/openneuro.org/ds004572/sourcedata/PLB_HYP_data_MASTER.csv
$PY - <<'P'
import pandas as pd
m = pd.read_csv('DATA_DIR/data/meta/PLB_HYP_data_MASTER.csv', encoding='utf-8-sig')
keep = ['bids_id'] + [f'{c}_{i}' for c in ('trial_type', 'description_type', 'hypnosis_depth') for i in range(1, 5)] + [c for c in m.columns if c.startswith('CZ_alpha_')]
c = m[keep].dropna(subset=['bids_id']); c['bids_id'] = c.bids_id.astype(int); c.to_csv('DATA_DIR/work/results/ds004572_conditions.csv', index=False)
P
# 2. synthetic dry run (pipeline check, no real data)
S=/tmp/ubm89_synth; rm -rf $S; $PY "$HERE/synth.py" $S/cache && $PY "$HERE/analysis.py" --cache $S/cache --out $S/results --nnull 4 --nperm 200 --nboot 50 > $S.log 2>&1
# 3. sleep training set (BOAS ds005555, first night per person, 48 people)
curl -s https://s3.amazonaws.com/openneuro.org/ds005555/participants.tsv > DATA_DIR/data/boas/participants.tsv
$PY - <<'P'
import csv
seen, sel = set(), []
for r in csv.DictReader(open('DATA_DIR/data/boas/participants.tsv'), delimiter='\t'):
    if r['pid'] not in seen: seen.add(r['pid']); sel.append(r['participant_id'])
open('DATA_DIR/data/boas/selected.txt', 'w').write('\n'.join(sel[:48]) + '\n')
P
bash "$HERE/fetch_boas.sh"
rm -rf DATA_DIR/work/cache/lock_*      # stale locks from interrupted builds
bash "$HERE/build_boas_all.sh"
# 4. hypnosis sets (download, embed, delete raw; one fresh process per subject)
P=2 bash "$HERE/build_hyp_all.sh"
# 5. analysis + figure
$PY "$HERE/analysis.py" --cache DATA_DIR/work/cache --out "$ROOT/results" --nnull 200 --nperm 10000 --nboot 2000 | tee "$ROOT/results/analysis_log.txt"
$PY "$HERE/figures.py" "$ROOT/results" "$ROOT/results"
