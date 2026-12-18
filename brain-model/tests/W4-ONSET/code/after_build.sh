#!/bin/bash
# run once the ds007181 build has finished: all arms, null, exploratory HGB, report, tables
W=DATA_DIR/w4; P=DATA_DIR/ubenv/bin/python; cd $W
until grep -q "BUILD FINISHED" results/logs/build_ds007181.log; do sleep 60; done
missing=$(( 59 - $(ls cache/ds007181/*.npz | wc -l) )); echo "missing nights: $missing" >> results/logs/after_build.log
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ATTN_THREADS=1
$P code/analyze.py cv ds007181 handz base+handz hand small base perm noeye small+handz perm+handz noeye+handz handz+periph base+handz+periph > results/logs/cv_ds_a.log 2>&1 &
$P code/analyze.py cv ds007181 handz+alpha base+handz+alpha eog emg eog+emg alphaonly time handz+time base+handz+time hand+base stage5_handz stage5_base+handz > results/logs/cv_ds_b.log 2>&1 &
$P code/analyze.py cv ds007181 attn_base attn_perm attn_base+handz attn_perm+handz > results/logs/cv_ds_c.log 2>&1 &
$P code/analyze.py cv ds007181 hgb_handz hgb_handz+periph+alpha hgb_base+handz hgb_base+handz+periph+alpha > results/logs/cv_ds_d.log 2>&1 &
# null needs handz and base+handz first
until [ -f results/arms/ds007181_base+handz.npz ]; do sleep 30; done
wait
for k in 0 50 100 150; do $P code/analyze.py null ds007181 $k $((k+50)) > results/logs/null_ds_$k.log 2>&1 & done; wait
$P code/analyze.py report > results/logs/report.log 2>&1; $P code/tables.py >> results/logs/report.log 2>&1
echo "AFTER BUILD DONE" >> results/logs/after_build.log
