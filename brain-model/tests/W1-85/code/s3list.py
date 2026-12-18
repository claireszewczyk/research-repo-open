"""List an OpenNeuro S3 prefix -> lines 'key size' (handles pagination)."""
import sys, re, urllib.request, urllib.parse
def s3list(prefix):
    out, tok = [], None
    while True:
        q = {'list-type': '2', 'prefix': prefix}
        if tok: q['continuation-token'] = tok
        x = urllib.request.urlopen('https://s3.amazonaws.com/openneuro.org?' + urllib.parse.urlencode(q), timeout=60).read().decode()
        for c in re.findall(r'<Contents>(.*?)</Contents>', x, re.S):
            out.append((re.search(r'<Key>(.*?)</Key>', c).group(1), int(re.search(r'<Size>(\d+)</Size>', c).group(1))))
        m = re.search(r'<NextContinuationToken>(.*?)</NextContinuationToken>', x)
        if not m: return out
        tok = m.group(1)
if __name__ == '__main__':
    for k, s in s3list(sys.argv[1]): print(k, s)
