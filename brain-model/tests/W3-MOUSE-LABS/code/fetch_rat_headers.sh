#!/bin/bash
# Rat (ds006269) metadata and headers only; the big .eeg payloads are streamed one rat at a time by build_rat.py.
D=DATA_DIR/data; B=https://s3.amazonaws.com/openneuro.org
python3 - <<'P' > $D/rat_list.tsv
import re,urllib.request,urllib.parse
tok=None
while True:
    u="https://s3.amazonaws.com/openneuro.org?list-type=2&prefix=ds006269/"+("&continuation-token="+urllib.parse.quote(tok,safe="") if tok else "")
    t=urllib.request.urlopen(u).read().decode()
    for k,s in re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>',t): print(k+"\t"+s)
    m=re.search(r'<NextContinuationToken>([^<]+)',t)
    if not m: break
    tok=m.group(1)
P
grep -E 'sub-(0[1-9]|1[0-9]|2[0-4])/ses-01/|participants|README|dataset_description' $D/rat_list.tsv | grep -v '\.eeg	' | cut -f1 | while read k; do mkdir -p $(dirname $D/$k); [ -s $D/$k ] || curl -s --retry 4 -o $D/$k $B/$k; done
echo RAT_HEADERS_DONE
