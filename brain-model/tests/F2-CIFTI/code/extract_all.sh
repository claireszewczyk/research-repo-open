#!/bin/bash
# One fresh process per subject; resumable (finished subjects are skipped via their .npz).
cd "$(dirname "$0")/.."
PY="${VENV:-DATA_DIR/ubenv}/bin/python -I"
MODE=${MODE:-main}
for ds in ${DATASETS:-ds000009 ds001748 ds001242}; do
  for sub in $($PY -c "import json;print(' '.join(sorted(json.load(open('results/inventory.json'))['$ds'])))"); do
    out=cache/feat/$ds/$sub.npz; [ "$MODE" = base ] && out=cache/feat_base/$ds/$sub.npz
    [ -f "$out" ] && continue
    $PY code/pipeline.py $ds $sub --mode $MODE 2>&1 | grep -v -i warning
  done
done
echo EXTRACT_DONE
