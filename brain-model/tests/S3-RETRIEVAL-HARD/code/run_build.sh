#!/bin/bash
# Cache label-free features, one fresh process per unit (resumable; raw downloads deleted after each unit).
cd "$(dirname "$0")"
PY=DATA_DIR/ubenv/bin/python
W=${S3_WORK:-DATA_DIR/data/work_s3}
for lab in hmc zan eesm france cuba; do
  while read -r u; do
    [ -z "$u" ] && continue
    for try in 1 2; do
      $PY build.py "$lab" "$u" 2>&1 | grep -vE "INFO|Warning" | tail -2 && [ -f "$W/$lab/$u.npz" ] && break
      echo "retry $lab $u"
    done
  done < "$W/units_$lab.txt"
done
echo BUILD_DONE
