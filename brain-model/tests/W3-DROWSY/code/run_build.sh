#!/bin/bash
# Run every manifest line, two recordings at a time (memory ~3 GB each, 2 threads each).
cd DATA_DIR/w3drowsy
grep -v '^#' ${1:-results/manifest.tsv} | tr '\t' '\034' | xargs -P 2 -I{} bash -c 'IFS=$'"'"'\034'"'"' read -r a b c d e f <<< "{}"; code/run_one.sh "$a" "$b" "$c" "$d" "$e" "$f"'
