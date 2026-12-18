#!/bin/bash
# W6 one-shot rerun: download+build caches, pre-registered main k-shot, arm selection, combo,
# post-selection checks (kill / random split / null / twin / warm), and summaries.
# CPU only. Needs: venv with universal-brain (facebookresearch, CC BY-NC weights), mne, pyriemann, sklearn.
# Expect ~10-14 h on 4 cores. Every step resumes from per-subject files already on disk.
set -e
cd "$(dirname "$0")"; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1
P=${PY:-DATA_DIR/ubenv/bin/python}
$P preflight.py                          # one subject per dataset: channels + labels
bash run_build.sh                        # fresh process per subject; caches embeddings once (cache/<ds>/<sub>.npz)
for ds in ds004362 ds006593 ds007221; do $P analyze.py main $ds --workers 4; done
$P summarize.py select                   # frozen arm from odd ds004362 subjects -> results/selection.json
S=$($P -c "import json;print(json.load(open('../results/selection.json'))['selected_ubm_arm'])")
for ds in ds004362 ds006593 ds007221; do
  $P analyze.py main $ds --arms combo:$S,perm:combo:$S --tag _combo --workers 4
done
bash run_post.sh $S
$P summarize.py primary                  # -> results/primary.json
$P summarize.py extras                   # -> results/extras.json
