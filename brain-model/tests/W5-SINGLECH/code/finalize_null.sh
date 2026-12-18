#!/bin/bash
# waits for the ds007181 null (200 reps), then recomputes summary/tables and the zip.
cd DATA_DIR/w5/code; PY=DATA_DIR/ubenv/bin/python
while [ $(ls DATA_DIR/w5/results/null | grep -c ds007181) -lt 200 ]; do sleep 300; done
W5_DSETS=ds007181,ds005207 $PY -I analyze.py boot > DATA_DIR/w5/meta/boot_final.log 2>&1
$PY -I make_tables.py DATA_DIR/w5/results >> DATA_DIR/w5/meta/boot_final.log 2>&1
$PY - <<'P'
import json, glob, csv
rows=[json.load(open(f)) for f in sorted(glob.glob('DATA_DIR/w5/results/null/*.json'))]
with open('DATA_DIR/w5/results/null_reps.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['ds','rep','kappa_HANDz','kappa_UBMz-b+HANDz','delta'])
    for r in rows: w.writerow([r['ds'],r['rep'],r['kappa']['HANDz'],r['kappa']['UBMz-b+HANDz'],r['delta']])
P
echo "NULLFINAL $(date -u +%H:%M)" >> DATA_DIR/w5/meta/pipeline.log
