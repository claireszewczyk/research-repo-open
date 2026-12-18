#!/bin/bash
# HMC shards 0-2 (recordings SN001.. in card order, 8 per shard) and first 20 ds007181 PSG nights (sorted by subject id)
set -u
cd DATA_DIR
for s in 0 1 2; do
  ./ubenv/bin/python -c "from huggingface_hub import hf_hub_download as d; d('dronefreak/HMC-Sleep-Staging','data/train-0000$s-of-00019.parquet',repo_type='dataset',local_dir='DATA_DIR/data/hmc')" 2>&1 | grep -v Warn
  echo "hmc shard $s done"
done &
mkdir -p data/zan
S3=https://s3.amazonaws.com/openneuro.org
while read k; do
  stem=${k%_eeg.edf}; sub=$(echo $k | cut -d/ -f2)
  [ -f data/zan/$sub.edf ] || { curl -sfS --retry 4 -o data/zan/$sub.edf.part "$S3/$k" && mv data/zan/$sub.edf.part data/zan/$sub.edf; }
  curl -sfS --retry 4 -o data/zan/$sub.events.tsv "$S3/${stem}_events.tsv"
  echo "zan $sub done"
done < w6/meta/zan_selected.txt
wait
echo ALLDONE
