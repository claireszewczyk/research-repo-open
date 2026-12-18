"""s3list.py <dataset> -> prints key\tsize for every object (paginated S3 ListObjectsV2). Copied from W3."""
import sys, urllib.request, urllib.parse, re
ds = sys.argv[1]; tok = None
while True:
    q = {"list-type": "2", "prefix": ds + "/"}
    if tok: q["continuation-token"] = tok
    x = urllib.request.urlopen("https://s3.amazonaws.com/openneuro.org?" + urllib.parse.urlencode(q)).read().decode()
    for k, s in re.findall(r"<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>", x):
        print(f"{k}\t{s}")
    m = re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>", x)
    if not m: break
    tok = m.group(1)
