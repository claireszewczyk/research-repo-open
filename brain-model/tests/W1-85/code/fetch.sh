#!/bin/bash
# fetch file list "key size" into cwd keeping basename; verify size
B=https://s3.amazonaws.com/openneuro.org
while read k s; do f=$(basename $k); if [ -f "$f" ] && [ $(stat -c%s "$f") = "$s" ]; then continue; fi
 for i in 1 2 3 4; do curl -s -o "$f.part" "$B/$k" && [ $(stat -c%s "$f.part") = "$s" ] && mv "$f.part" "$f" && break; sleep $((i*5)); done
 [ -f "$f" ] || echo "FAIL $k"; done
