#!/bin/bash
# Download MSSV (ds006366) from the official OpenNeuro S3 bucket; size-check each file against the listing.
set -u
B=https://s3.amazonaws.com/openneuro.org; D=DATA_DIR/data
python3 - <<'P' > $D/mssv_list.tsv
import urllib.request,re
keys=[];tok=None
while True:
    u="https://s3.amazonaws.com/openneuro.org?list-type=2&prefix=ds006366/"+("&continuation-token="+urllib.parse.quote(tok) if tok else "")
    t=urllib.request.urlopen(u).read().decode()
    keys+=re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>',t)
    m=re.search(r'<NextContinuationToken>([^<]+)</NextContinuationToken>',t)
    if not m: break
    tok=m.group(1)
for k,s in keys: print(k+"\t"+s)
P
while IFS=$'\t' read k s; do
  f=$D/$k; mkdir -p $(dirname $f)
  for a in 1 2 3 4; do
    [ -f $f ] && [ $(stat -c%s $f) = $s ] && break
    curl -s --retry 4 -o $f.part $B/$k && mv $f.part $f
  done
  [ $(stat -c%s $f) = $s ] || echo "SIZE MISMATCH $k"
done < $D/mssv_list.tsv
echo FETCH_DONE
