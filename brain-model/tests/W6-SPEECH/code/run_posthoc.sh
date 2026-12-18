#!/bin/bash
cd DATA_DIR/w6/code; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
xargs -P 2 -I{} sh -c 'd=$(echo {} | cut -d: -f1); s=$(echo {} | cut -d: -f2); DATA_DIR/ubenv/bin/python posthoc_unwhitened.py $d $s 2>&1 | grep -v -i warn' < ../logs/subjects.txt
echo POSTHOCDONE
