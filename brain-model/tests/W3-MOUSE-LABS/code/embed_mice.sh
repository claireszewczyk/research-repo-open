#!/bin/bash
export WORK=${WORK:-DATA_DIR/data/w3work} PYTHONWARNINGS=ignore
cd "$(dirname "$0")/.."; PY=DATA_DIR/ubenv/bin/python
[ -f $WORK/mouse.npz ] || $PY code/merge_embed.py merge_mouse
for it in mouse_ubm_Cz mouse_perm_Cz mouse_ubm2ch_Cz mouse_ubm_Fp1 mouse_ubm_Fz mouse_ubm_Pz mouse_ubm_Oz mouse_ubm_C3 mouse_ubm_T7 mouse_ubm_O1; do
  [ -f $WORK/emb_$it.npy ] || $PY code/merge_embed.py $it 2>&1 | grep -v -E "INFO|WARN|warn"
done
echo EMBED_MICE_DONE
