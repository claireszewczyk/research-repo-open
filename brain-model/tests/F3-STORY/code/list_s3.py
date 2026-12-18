"""List S3 keys+sizes under a prefix (paginated). usage: list_s3.py <bucket_url> <prefix> <out.tsv>"""
import sys, re, subprocess, urllib.parse
base, prefix, out = sys.argv[1:4]
tok, rows = None, []
while True:
    q = f"{base}/?list-type=2&prefix={urllib.parse.quote(prefix)}"
    if tok: q += "&continuation-token=" + urllib.parse.quote(tok)
    x = subprocess.run(["curl", "-sSf", q], capture_output=True, text=True, check=True).stdout
    rows += re.findall(r"<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>", x)
    m = re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>", x)
    if not m: break
    tok = m.group(1)
open(out, "w").write("".join(f"{k}\t{s}\n" for k, s in rows))
print(len(rows))
