#!/bin/bash
# fresh process per variant
cd DATA_DIR/check
for v in V0 V1 V2 V3 V4 V5 V6 Hcat; do
  [ -f DATA_DIR/data/bab/emb_$v.npz ] || NT=2 NP=2 python code/battery_ab.py embed $v 2>&1 | grep -v -iE "warn|INFO"
done

# exact baseline with the official processor (original code), main band only
mkdir -p DATA_DIR/data/bab/off
for lab in hust aalborgc2; do [ -f DATA_DIR/data/bab/off/${lab}_main.npz ] || python DATA_DIR/past/batt/idea30-battery-soh/code/embed.py DATA_DIR/data/win $lab main DATA_DIR/data/bab/off/${lab}_main.npz 2 2>&1 | grep -v -iE "warn|INFO"; done
echo OFF_DONE
