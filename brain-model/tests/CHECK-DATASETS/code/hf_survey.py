import json, urllib.request, os, sys
from concurrent.futures import ThreadPoolExecutor
IDS=sys.argv[2:]
def j(u):
    return json.loads(urllib.request.urlopen(u,timeout=60).read())
def one(i):
    o={'id':i}
    try:
        m=j(f'https://huggingface.co/api/datasets/{i}')
        o['gated']=m.get('gated'); o['private']=m.get('private')
        cd=m.get('cardData') or {}
        o['license']=cd.get('license'); o['tags']=m.get('tags',[])[:30]
        o['n_files']=len(m.get('siblings',[]))
        try:
            t=j(f'https://huggingface.co/api/datasets/{i}/tree/main?recursive=true')
            o['files']=[(x['path'],x.get('size',0)) for x in t if x['type']=='file'][:3000]
            o['total_bytes']=sum(x.get('size',0) for x in t if x['type']=='file')
        except Exception as e: o['tree_err']=repr(e)
        try:
            o['readme']=urllib.request.urlopen(f'https://huggingface.co/datasets/{i}/raw/main/README.md',timeout=60).read().decode('utf-8','replace')[:6000]
        except Exception as e: o['readme_err']=repr(e)
    except Exception as e: o['err']=repr(e)
    return o
with ThreadPoolExecutor(8) as ex: res=list(ex.map(one,IDS))
json.dump(res,open(sys.argv[1],'w'))
for r in res: print(r['id'], r.get('license'), r.get('gated'), round(r.get('total_bytes',0)/1e6,1),'MB', r.get('n_files'), r.get('err',''))
