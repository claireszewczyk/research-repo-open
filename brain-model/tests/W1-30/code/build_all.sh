#!/bin/bash
# Fresh python process per HUST cell (memory lesson from round 2); cell 1-1 excluded (structure pilot).
set -e
PY=python; C=DATA_DIR/idea30-battery-soh/code
ZIP=DATA_DIR/data/hust/our_data.zip; WIN=DATA_DIR/data/win; AAL=DATA_DIR/data/aalborg
LOG=DATA_DIR/idea30-battery-soh/results/build_log.jsonl
CELLS=$($PY -c "import zipfile;print(' '.join(n.split('/')[-1][:-4] for n in zipfile.ZipFile('$ZIP').namelist() if n.endswith('.pkl') and not n.endswith('/1-1.pkl')))")
for c in $CELLS; do [ -f $WIN/hust_$c.npz ] || echo $c; done | xargs -P 2 -I{} sh -c "$PY $C/build_windows.py hust {} $ZIP $WIN >> $LOG"
$PY $C/build_windows.py aalborg $AAL $WIN >> $LOG
echo BUILD_DONE
