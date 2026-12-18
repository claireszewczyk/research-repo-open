"""List every key under an OpenNeuro S3 prefix -> TSV (key, size). (from CHECK home-turf)"""
import sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET
ds, out = sys.argv[1], sys.argv[2]
B = "https://s3.amazonaws.com/openneuro.org"
ns = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
marker, rows = "", []
while True:
    q = urllib.parse.urlencode({"prefix": ds + "/", "marker": marker})
    root = ET.fromstring(urllib.request.urlopen(f"{B}?{q}").read())
    for c in root.findall("s:Contents", ns):
        rows.append((c.find("s:Key", ns).text, int(c.find("s:Size", ns).text)))
    if root.find("s:IsTruncated", ns).text != "true":
        break
    marker = rows[-1][0]
with open(out, "w") as f:
    for k, s in rows:
        f.write(f"{k}\t{s}\n")
print(ds, len(rows), "keys", round(sum(s for _, s in rows) / 1e9, 2), "GB")
