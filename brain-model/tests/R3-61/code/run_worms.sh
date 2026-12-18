#!/bin/bash
# One python process per worm.
cd "$(dirname "$0")"
for f in DATA_DIR/feat/worm/prep/*.npz; do w=$(basename $f .npz); UB_THREADS=1 python worm_embed.py $w >> DATA_DIR/r3-61/logs/worm_embed.log 2>&1; done
echo WORMSDONE >> DATA_DIR/r3-61/logs/worm_embed.log
