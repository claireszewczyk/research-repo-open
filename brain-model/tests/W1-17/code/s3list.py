"""List S3 keys (with sizes) under an OpenNeuro prefix, following pagination. Usage: s3list.py <prefix> <out.tsv> [substring]"""
import sys, re, urllib.request, urllib.parse
pre, out = sys.argv[1], sys.argv[2]; sub = sys.argv[3] if len(sys.argv) > 3 else ""
tok, rows = None, []
while True:
    q = {"list-type": "2", "prefix": pre}
    if tok: q["continuation-token"] = tok
    x = urllib.request.urlopen("https://s3.amazonaws.com/openneuro.org?" + urllib.parse.urlencode(q)).read().decode()
    for k, s in re.findall(r"<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>", x):
        if sub in k: rows.append((k, s))
    m = re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>", x)
    if not m: break
    tok = m.group(1)
open(out, "w").write("".join(f"{k}\t{s}\n" for k, s in rows))
print(len(rows))
