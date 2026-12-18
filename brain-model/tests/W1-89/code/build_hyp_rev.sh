#!/bin/bash
# Second worker: same builders, reverse order (lock files prevent collisions).
cd "$(dirname "$0")"; export UBM_THREADS=2
for i in $(seq 52 -1 1); do s=$(printf "sub-%02d" $i); python build_h4572.py $s 2>&1 | grep -vE "WARNING|HF_TOKEN|INFO|notch"; done
for i in $(seq 9 -1 1); do s=$(printf "sub-%03d" $i); python build_h6437.py $s 2>&1 | grep -vE "WARNING|HF_TOKEN|INFO|notch"; done
echo REV_DONE
