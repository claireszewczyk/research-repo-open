#!/bin/bash
# secondary: NC broadband (HH/BH) 2005-2006, after the main downloads finish
cd DATA_DIR/r312; . .venv/bin/activate
while ! grep -q "sc 2008 done" DATA_DIR/r312_dl/dl.log; do sleep 20; done
for y in 2005 2006; do
  f=DATA_DIR/r312_dl/nc/$y.h5
  curl -sSL --retry 5 -o $f.part https://huggingface.co/datasets/AI4EPS/quakeflow_nc/resolve/main/waveform_h5/$y.h5 && mv $f.part $f
  python -I code/extract.py $f NC data_feats/win_NCBB_$y.npz && rm -f $f
  echo "ncbb $y extracted $(date -u +%T)"
done
while ! grep -q ALLDONE embed.log; do sleep 30; done
for y in 2005 2006; do (cd code && BB_ONLY=1 python embed.py ../data_feats/win_NCBB_$y.npz ../data_feats/featbb_NC_$y.npz 4 2>&1 | grep -v -iE "warn|INFO"); done
echo NCBB_DONE
