import sys,re,urllib.request,urllib.parse
def ls(prefix, delim=True):
    out=[];pre=[];tok=None
    while True:
        q={'list-type':'2','prefix':prefix}
        if delim: q['delimiter']='/'
        if tok: q['continuation-token']=tok
        t=urllib.request.urlopen('https://s3.amazonaws.com/openneuro.org?'+urllib.parse.urlencode(q),timeout=60).read().decode()
        out+=re.findall(r'<Key>(.*?)</Key>.*?<Size>(\d+)</Size>',t)
        pre+=re.findall(r'<Prefix>(.*?)</Prefix>',t)[1:] if delim else []
        m=re.search(r'<NextContinuationToken>(.*?)</NextContinuationToken>',t)
        if not m: break
        tok=m.group(1)
    return out,pre
if __name__=='__main__':
    k,p=ls(sys.argv[1], len(sys.argv)<3)
    for a,b in k: print(a,b)
    for x in p: print('DIR',x)
