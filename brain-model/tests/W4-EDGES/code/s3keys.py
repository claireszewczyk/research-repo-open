"""s3keys.py <ds>: list every key and size of an OpenNeuro dataset on S3 (tab-separated)."""
import re, sys, urllib.parse, urllib.request
ds, tok = sys.argv[1], None
while True:
    u = f"https://s3.amazonaws.com/openneuro.org?prefix={ds}/&list-type=2" + (f"&continuation-token={urllib.parse.quote(tok)}" if tok else "")
    t = urllib.request.urlopen(u).read().decode()
    for k, s in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", t):
        print(f"{k}\t{s}")
    m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", t)
    if not m:
        break
    tok = m.group(1)
