"""s3list.py <dataset> [prefix] -> prints key<TAB>size for every object (paginated, anonymous S3 list v2)."""
import sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET
ds = sys.argv[1]; pre = sys.argv[2] if len(sys.argv) > 2 else ""
ns = "{http://s3.amazonaws.com/doc/2006-03-01/}"
tok = None
while True:
    q = {"list-type": "2", "prefix": f"{ds}/{pre}"}
    if tok: q["continuation-token"] = tok
    x = ET.fromstring(urllib.request.urlopen("https://s3.amazonaws.com/openneuro.org?" + urllib.parse.urlencode(q)).read())
    for c in x.iter(ns + "Contents"):
        print(c.find(ns + "Key").text, c.find(ns + "Size").text, sep="\t")
    if x.find(ns + "IsTruncated").text != "true": break
    tok = x.find(ns + "NextContinuationToken").text
