import re,sys,urllib.request,urllib.parse
def ls(prefix):
    keys=[];tok=None
    while True:
        u="https://s3.amazonaws.com/openneuro.org?list-type=2&max-keys=1000&prefix="+urllib.parse.quote(prefix)+(("&continuation-token="+urllib.parse.quote(tok)) if tok else "")
        x=urllib.request.urlopen(u).read().decode()
        keys+=list(zip(re.findall(r"<Key>(.*?)</Key>",x),map(int,re.findall(r"<Size>(\d+)</Size>",x))))
        m=re.search(r"<NextContinuationToken>(.*?)</NextContinuationToken>",x)
        if not m: return keys
        tok=m.group(1)
if __name__=="__main__":
    for d in sys.argv[1:]:
        k=ls(d+"/")
        subs=sorted(set(re.findall(r"/(sub-[^/]+)/"," ".join(a for a,_ in k))))
        ext={}
        for a,s in k:
            e=a.rsplit('.',1)[-1]; ext[e]=ext.get(e,0)+s
        print("==",d,len(k),"files",len(subs),"subs",{e:round(v/1e9,2) for e,v in ext.items() if v>1e7})
        ev=[a for a,_ in k if a.endswith("events.tsv")]
        print("  ex:",ev[:3])
