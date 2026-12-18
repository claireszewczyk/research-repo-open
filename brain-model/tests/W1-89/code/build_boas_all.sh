#!/bin/bash
# Fresh python process per night; 2 workers x 2 threads.
cd "$(dirname "$0")"
export UBM_THREADS=2
cat DATA_DIR/data/boas/selected.txt | xargs -P 2 -I{} sh -c 'python build_boas.py {} 2>&1 | grep -vE "WARNING|HF_TOKEN|INFO|notch"'
echo BOAS_BUILD_DONE
