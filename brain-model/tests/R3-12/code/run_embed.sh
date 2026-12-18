#!/bin/bash
cd DATA_DIR/r312; . .venv/bin/activate
for item in SC:2004 SC:2005 SC:2006 SC:2007 NC:1993 NC:1994 NC:1995 NC:1996 NC:1997 NC:1998 NC:1999 NC:2000 NC:2001 NC:2002 NC:2003 SC:2008; do
  net=${item%%:*}; y=${item##*:}; w=data_feats/win_${net}_$y.npz; o=data_feats/feat_${net}_$y.npz
  while [ ! -f $w ]; do sleep 15; done
  [ -f $o ] || (cd code && SAMPLE_P_NC=0.42 python embed.py ../$w ../$o 4 2>&1 | grep -v -iE "warn|INFO")
done
echo ALLDONE
