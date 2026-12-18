#!/bin/bash
# ds004572 (52 subjects) then ds006437 (9 subjects); fresh python process per subject; raw deleted after each.
cd "$(dirname "$0")"
export UBM_THREADS=${UBM_THREADS:-2}
P=${P:-1}
seq -f "sub-%02g" 1 52 | xargs -P $P -I{} sh -c 'python build_h4572.py {} 2>&1 | grep -vE "WARNING|HF_TOKEN|INFO|notch"'
echo H4572_DONE
seq -f "sub-%03g" 1 9 | xargs -P $P -I{} sh -c 'python build_h6437.py {} 2>&1 | grep -vE "WARNING|HF_TOKEN|INFO|notch"'
echo H6437_DONE
