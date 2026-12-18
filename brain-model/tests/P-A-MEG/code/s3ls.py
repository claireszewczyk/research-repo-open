import sys, re, urllib.request
def ls(prefix):
    out=[]; tok=None
    while True:
        u=f"https://s3.amazonaws.com/openneuro.org?list-type=2&prefix={prefix}"+(f"&continuation-token={urllib.parse.quote(tok)}" if tok else "")
        x=urllib.request.urlopen(u).read().decode()
        out+=re.findall(r'<Key>([^<]*)</Key>.*?<Size>(\d+)</Size>',x)
        m=re.search(r'<NextContinuationToken>([^<]*)<',x)
        if not m: return out
        tok=m.group(1)
import urllib.parse
if __name__=="__main__":
    for k,s in ls(sys.argv[1]): print(int(s)/1e6, k)
