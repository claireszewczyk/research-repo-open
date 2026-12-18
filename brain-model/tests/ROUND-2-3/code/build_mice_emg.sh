#!/bin/bash
# One fresh Python process per mouse (memory grows inside a long-lived process). $1 = start (0/1), $2 = step.
PY=${PY:-python}
for i in $(seq $1 $2 91); do $PY build_windows.py mouseemg:$i/92 || echo "FAILED mouse index $i"; done
