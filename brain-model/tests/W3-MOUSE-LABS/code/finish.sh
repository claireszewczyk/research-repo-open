#!/bin/bash
export WORK=${WORK:-DATA_DIR/data/w3work} PYTHONWARNINGS=ignore
cd "$(dirname "$0")/.."; PY=DATA_DIR/ubenv/bin/python
while ! grep -q EMBED_MICE_DONE logs/embed_mice.log; do sleep 20; done
$PY code/merge_embed.py hand
for it in rat_ubm_Cz rat_perm_Cz; do [ -f $WORK/emb_$it.npy ] || $PY code/merge_embed.py $it 2>&1 | grep emb_; done
$PY code/analysis.py results/results.json --nnull 200 > logs/analysis.log 2>&1
$PY code/summarise.py results/results.json > results/summary.md
echo FINISH_DONE >> logs/analysis.log
