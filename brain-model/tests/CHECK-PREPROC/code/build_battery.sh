#!/bin/bash
# Rebuild the idea-30 battery V(q) windows with the original code (fresh process per cell).
set -e
C=DATA_DIR/past/batt/idea30-battery-soh/code; PY=python; ZIP=DATA_DIR/data/hust/our_data.zip; WIN=DATA_DIR/data/win; AAL=DATA_DIR/data/aalborg
$PY $C/fetch_aalborg.py $AAL
CELLS=$($PY -c "import zipfile;print(' '.join(n.split('/')[-1][:-4] for n in zipfile.ZipFile('$ZIP').namelist() if n.endswith('.pkl') and not n.endswith('/1-1.pkl')))")
for c in $CELLS; do [ -f $WIN/hust_$c.npz ] || echo $c; done | xargs -P 2 -I{} sh -c "$PY $C/build_windows.py hust {} $ZIP $WIN >> DATA_DIR/check/logs/build_log.jsonl"
$PY $C/build_windows.py aalborg $AAL $WIN >> DATA_DIR/check/logs/build_log.jsonl
echo BUILD_DONE
