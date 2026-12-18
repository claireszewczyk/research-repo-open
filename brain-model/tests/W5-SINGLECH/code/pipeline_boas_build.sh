cd DATA_DIR/w5/code
export NTHREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for u in $(DATA_DIR/ubenv/bin/python -I build.py ds005555 list); do
  DATA_DIR/ubenv/bin/python -I build.py ds005555 $u >> DATA_DIR/w5/meta/build_logs/ds005555_$u.log 2>&1 || echo "fail $u" >> DATA_DIR/w5/meta/build_logs/ds005555_$u.log
done
echo BOAS1DONE >> DATA_DIR/w5/meta/pipeline.log
