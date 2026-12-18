#!/bin/bash
# Incrementally runs the pre-registered main k-shot analysis on finished caches while builds continue.
cd DATA_DIR/w6/code; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1
P=DATA_DIR/ubenv/bin/python
while true; do
  for ds in ds004362 ds006593 ds007221; do
    [ -d DATA_DIR/w6/cache/$ds ] && $P analyze.py main $ds --workers 1 > /dev/null 2>>DATA_DIR/w6/data/main_loop_err.log
  done
  grep -q BUILD_ALL_DONE DATA_DIR/w6/data/build_master2.log && break
  sleep 60
done
for ds in ds004362 ds006593 ds007221; do $P analyze.py main $ds --workers 4 > /dev/null 2>>DATA_DIR/w6/data/main_loop_err.log; done
echo MAIN_DONE > DATA_DIR/w6/data/main_done.flag
