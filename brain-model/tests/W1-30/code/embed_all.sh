#!/bin/bash
# Embed every lab x variant in a fresh process each (cache in DATA_DIR/data/feat).
PY=python; C=DATA_DIR/idea30-battery-soh/code; W=${1:-DATA_DIR/data/win}; F=${2:-DATA_DIR/data/feat}
mkdir -p $F
for lab in aalborgc2 aalborgc4 hust; do for v in main k2 k5; do
  [ -f $F/${lab}_$v.npz ] || $PY $C/embed.py $W $lab $v $F/${lab}_$v.npz 4 2>&1 | grep -v -iE "warn|INFO"
done; done
echo EMBED_DONE
