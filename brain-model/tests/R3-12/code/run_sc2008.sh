#!/bin/bash
cd DATA_DIR/r312; . .venv/bin/activate
while [ ! -f data_feats/feat_NC_2003.npz ]; do sleep 5; done
pkill -f run_embed.sh; sleep 1; pkill -f "embed.py ../data_feats/win_SC_2008"; sleep 2; rm -f data_feats/feat_SC_2008.npz*
(cd code && SAMPLE_P_SC=0.55 python embed.py ../data_feats/win_SC_2008.npz ../data_feats/feat_SC_2008.npz 4 2>&1 | grep -v -iE "warn|INFO")
echo ALLDONE >> embed.log
echo SC2008_DONE
