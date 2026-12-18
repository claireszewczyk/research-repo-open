#!/bin/bash
# window each year file once downloaded, then delete it (streaming budget)
cd DATA_DIR/r312; . .venv/bin/activate
for item in NC:1993 NC:1994 NC:1995 NC:1996 NC:1997 NC:1998 NC:1999 NC:2000 NC:2001 NC:2002 NC:2003 SC:2004 SC:2005 SC:2006 SC:2007 SC:2008; do
  net=${item%%:*}; y=${item##*:}; lo=$(echo $net | tr A-Z a-z); f=DATA_DIR/r312_dl/$lo/$y.h5
  while [ ! -f $f ]; do sleep 10; done
  [ -f data_feats/win_${net}_$y.npz ] || python -I code/extract.py $f $net data_feats/win_${net}_$y.npz
  rm -f $f
done
echo ALLDONE
