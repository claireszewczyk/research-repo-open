#!/bin/bash
# Builds per-subject caches, one fresh process per subject, 2 in parallel x 2 threads.
cd DATA_DIR/w6/code
export NTHREADS=2 OMP_NUM_THREADS=2 PYTHONWARNINGS=ignore
P=DATA_DIR/ubenv/bin/python
list() { curl -s https://s3.amazonaws.com/openneuro.org/$1/participants.tsv | awk -F'\t' 'NR>1{print $1}' | tr -d '\r\357\273\277'; }
for ds in ds004362 ds006593 ds007221; do
  if [ $ds = ds007221 ]; then subs=$(curl -s https://s3.amazonaws.com/openneuro.org/ds007221/participants.tsv | awk -F'\t' '$5~/graz/{print $1}'); else subs=$(list $ds); fi
  for s in $subs; do [ -f DATA_DIR/w6/cache/$ds/$s.npz ] || echo "$ds $s"; done | \
    xargs -P 2 -L 1 bash -c '$0 build.py $1 $2 > DATA_DIR/w6/data/log_$1_$2.txt 2>&1; tail -1 DATA_DIR/w6/data/log_$1_$2.txt' $P
done
echo BUILD_ALL_DONE
