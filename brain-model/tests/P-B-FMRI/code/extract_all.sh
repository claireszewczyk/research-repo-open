#!/bin/bash
# Resumable: finished subjects are skipped (per-subject .npz checkpoints).
cd "$(dirname "$0")"
DATA_DIR/ubenv/bin/python -I pipeline.py ds002790 36 2>&1 | grep -viE "warn"
DATA_DIR/ubenv/bin/python -I pipeline.py ds002785 36 2>&1 | grep -viE "warn"
echo ALL_DONE
