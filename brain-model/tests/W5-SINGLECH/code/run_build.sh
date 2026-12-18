#!/bin/bash
# one fresh process per night; 2 workers x 2 threads; resumable (build.py skips finished nights); each night retried once
cd DATA_DIR/w5/code
DS="$*"; [ -z "$DS" ] && DS="ds005207 ds007181"
export NTHREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
for ds in $DS; do DATA_DIR/ubenv/bin/python -I build.py $ds list; done > DATA_DIR/tmp
paste -d' ' <(for ds in $DS; do n=$(DATA_DIR/ubenv/bin/python -I build.py $ds list | wc -l); yes $ds | head -$n; done) DATA_DIR/tmp > DATA_DIR/w5/meta/build_queue.txt
one() { ds=$1; u=$2; for t in 1 2; do DATA_DIR/ubenv/bin/python -I build.py $ds $u >> DATA_DIR/w5/meta/build_logs/${ds}_${u}.log 2>&1 && break; echo "retry $ds $u" >> DATA_DIR/w5/meta/build_logs/${ds}_${u}.log; done; grep -E "saved|exists" DATA_DIR/w5/meta/build_logs/${ds}_${u}.log | tail -1 || echo "FAILED $ds $u"; }
export -f one
mkdir -p DATA_DIR/w5/meta/build_logs
cat DATA_DIR/w5/meta/build_queue.txt | xargs -P 2 -L 1 bash -c 'one $0 $1'
echo ALLDONE
