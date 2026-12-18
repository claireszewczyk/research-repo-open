# Pass 1: modality of every OpenNeuro dataset from its S3 layout
import json, sys, re, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from s3list import ls
import urllib.request
B='https://s3.amazonaws.com/openneuro.org/'
def get(k, n=200000):
    try:
        req=urllib.request.Request(B+k, headers={'Range':f'bytes=0-{n-1}'})
        return urllib.request.urlopen(req,timeout=60).read().decode('utf-8','replace')
    except Exception as e: return None
MODS={'eeg','meg','ieeg','func','anat','dwi','fmap','beh','pet','nirs','motion','perf','micr','emg'}
def one(p):
    ds=p.strip('/')
    try:
        pre,keys=ls(p, maxpages=5)
        subs=[x for x in pre if re.search(r'/sub-[^/]+/$',x)]
        out={'ds':ds,'n_sub':len(subs),'top_files':[k for k,_ in keys]}
        mods=set(); exts=set(); ev=0
        for s in subs[:2]:
            _,k2=ls(s, delim=None, maxpages=2)
            for k,sz in k2:
                parts=k.split('/')
                for q in parts: 
                    if q in MODS: mods.add(q)
                m=re.search(r'_([a-z]+)\.(edf|bdf|vhdr|set|fif|eeg|nwb|mat|nii\.gz|nii|snirf|tsv|json|con|sqd|ds|mefd|vmrk|fdt|gdf|h5|csv)$',k)
                if m: exts.add(m.group(1)+'.'+m.group(2))
                if k.endswith('_events.tsv'): ev+=1
        out['mods']=sorted(mods); out['exts']=sorted(exts); out['events_in_first2']=ev
        d=get(ds+'/dataset_description.json')
        try: out['desc']=json.loads(d)
        except Exception: out['desc']=None
        return out
    except Exception as e:
        return {'ds':ds,'error':repr(e)}
P=json.load(open('results/all_prefixes.json'))
res=[]
with ThreadPoolExecutor(24) as ex:
    for i,r in enumerate(ex.map(one,P)):
        res.append(r)
        if i%200==0: print(i,flush=True)
tmp='results/survey1.json.tmp'; json.dump(res,open(tmp,'w')); os.replace(tmp,'results/survey1.json')
print('done',len(res))
