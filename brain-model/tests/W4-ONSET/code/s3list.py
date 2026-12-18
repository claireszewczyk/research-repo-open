import sys, re, urllib.request, urllib.parse
def s3list(prefix):
    out=[]; tok=None
    while True:
        q={'list-type':'2','prefix':prefix,'max-keys':'1000'}
        if tok: q['continuation-token']=tok
        t=urllib.request.urlopen('https://s3.amazonaws.com/openneuro.org?'+urllib.parse.urlencode(q),timeout=60).read().decode()
        for m in re.finditer(r'<Key>(.*?)</Key>.*?<Size>(\d+)</Size>',t): out.append((m.group(1),int(m.group(2))))
        m=re.search(r'<NextContinuationToken>(.*?)</NextContinuationToken>',t)
        if not m: break
        tok=m.group(1)
    return out
if __name__=='__main__':
    for k,s in s3list(sys.argv[1]): print(s,k)
