#!/bin/bash
# Post-selection runs on the frozen arm $1 (e.g. base_chz). Confirmation subjects only for ds004362 (even ids).
cd DATA_DIR/w6/code; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1
P=DATA_DIR/ubenv/bin/python; S=$1
EVEN=$(ls DATA_DIR/w6/cache/ds004362 | grep -v tmp | sed 's/.npz//' | awk -F- '{if ($2%2==0) print}' | paste -sd,)
for ds in ${DSLIST:-ds004362 ds007221 ds006593}; do
  if [ $ds = ds006593 ]; then H="xdts,wm,xdtsz,wmz"; else H="csp,fbcsp,ts,mdm,cspz,fbcspz,tsz,mdmz"; fi
  SUBS=""; [ $ds = ds004362 ] && SUBS="--subs $EVEN"
  $P analyze.py kill $ds --arms $S,combo:$S,$H $SUBS --workers 4 > /dev/null
  $P analyze.py random $ds --arms $S,combo:$S,$H --ks 10 $SUBS --workers 4 > /dev/null
  $P analyze.py null $ds --arms $S,combo:$S,$H --ks 2,5,10 $SUBS --reps 200 --workers 4 > /dev/null
  echo "$ds post done $(date)"
done
[ -z "$SKIPTW" ] && $P analyze.py twin ds007221 --workers 4 > /dev/null
for ds in ${DSLIST:-ds004362 ds007221 ds006593}; do
  $P analyze.py warm $ds --arms hand,$S,perm:$S,combo:$S --ndraw 5 --workers 4 > /dev/null
  echo "$ds warm done $(date)"
done
echo POST_DONE
