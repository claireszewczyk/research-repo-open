#!/bin/bash
# one fresh process per subject, 2 in parallel
cd DATA_DIR/w2_76
seq -f "sub-%03g" 1 40 | xargs -P 2 -I{} sh -c '[ -f results/subjects/{}.npz ] || python code/build_subject.py {} 2>&1 | grep -v WARNING | tail -2' >> results/build_log.txt
echo ALLDONE >> results/build_log.txt
