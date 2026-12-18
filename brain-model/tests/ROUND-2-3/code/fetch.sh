#!/bin/bash
# Download primary data from the public OpenNeuro S3 bucket (official mirror of openneuro.org). Idempotent.
set -u
D=${DATA:-DATA_DIR/data}; B=https://s3.amazonaws.com/openneuro.org
list() { python3 - "$1" <<'PY'
import re, sys, urllib.request, urllib.parse
ds = sys.argv[1]; tok = None
while True:
    u = f"https://s3.amazonaws.com/openneuro.org?list-type=2&prefix={ds}/&max-keys=1000"
    if tok: u += "&continuation-token=" + urllib.parse.quote(tok, safe="")
    x = urllib.request.urlopen(u, timeout=60).read().decode()
    for k in re.findall(r"<Key>([^<]*)</Key>", x): print(k)
    m = re.search(r"<NextContinuationToken>([^<]*)", x)
    if not m: break
    tok = m.group(1)
PY
}
get() { [ -s "$D/$1" ] || { mkdir -p "$(dirname "$D/$1")"; curl -s --retry 4 -o "$D/$1" "$B/$1"; }; }
for ds in ds006695 ds006366 ds004784; do
  list $ds | grep -vE '/\.|/code/|derivatives' | while read k; do
    case $ds in ds004784) [[ $k == *sub-001/* || $k != *sub-* ]] || continue;; esac
    get "$k"; done
done
list ds006269 | grep -E 'sub-(0[1-9]|1[0-2])/ses-01/|participants|README' | grep -v '\.eeg$' | while read k; do get "$k"; done
echo fetched
