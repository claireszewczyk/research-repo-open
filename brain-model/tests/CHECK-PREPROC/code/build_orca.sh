#!/bin/bash
# Rebuild W2 #4 DCLDE band-envelope windows + HAND with the original code (12 chunks, same seeds).
PY=python; OC=DATA_DIR/past/orca/code
seq 0 11 | xargs -P ${NPAR:-2} -I{} sh -c "[ -f DATA_DIR/data/ofeat/dclde_\$(printf %03d {}).npz ] || NUMBA_CACHE_DIR=DATA_DIR/data/nbcache_{} OMP_NUM_THREADS=1 $PY $OC/build_features.py dclde DATA_DIR/past/orca/results/dclde_sample.csv {} 12 DATA_DIR/data/ofeat DATA_DIR/data/dclde"
echo ORCA_BUILD_DONE
