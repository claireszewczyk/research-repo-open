# Pass 2: for every ephys dataset, read README, participants.tsv, one events.tsv, one sidecar; full key listing for size + truncation check
import json, re, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from s3list import ls
B='https://s3.amazonaws.com/openneuro.org/'
def get(k, n=60000):
    try:
        req=urllib.request.Request(B+k, headers={'Range':f'bytes=0-{n-1}'})
        return urllib.request.urlopen(req,timeout=60).read().decode('utf-8','replace')
    except Exception: return None
DATA=re.compile(r'_(eeg|meg|ieeg)\.(edf|bdf|vhdr|eeg|set|fdt|fif|con|sqd|mefd|nwb|mat|gdf)$|\.ds/')
def one(r):
    ds=r['ds']; o={'ds':ds}
    _,keys=ls(ds+'/', delim=None, maxpages=40)
    o['n_keys']=len(keys); o['listing_complete']=len(keys)<40000
    o['total_bytes']=sum(s for _,s in keys)
    data=[(k,s) for k,s in keys if DATA.search(k)]
    o['n_data_files']=len(data); o['data_bytes']=sum(s for _,s in data)
    o['zero_byte_data']=[k for k,s in data if s==0][:20]
    # small-outlier check per extension: files < 5% of median size for same ext
    from statistics import median
    byext={}
    for k,s in data: byext.setdefault(k.rsplit('.',1)[-1],[]).append((k,s))
    tiny=[]
    for e,L in byext.items():
        if len(L)>=4:
            m=median(s for _,s in L)
            tiny+=[(k,s) for k,s in L if s< 0.05*m]
    o['tiny_data_files']=tiny[:20]; o['data_exts']=sorted(byext)
    # vhdr/eeg pairing, set/fdt pairing
    ks=set(k for k,_ in keys)
    o['vhdr_missing_eeg']=[k for k in ks if k.endswith('.vhdr') and k[:-5]+'.eeg' not in ks and k[:-5]+'.dat' not in ks][:10]
    o['tasks']=sorted(set(re.findall(r'task-([A-Za-z0-9]+)',' '.join(k for k,_ in data))))[:30]
    ev=[k for k,_ in keys if k.endswith('_events.tsv') and '/sub-' in k]
    o['n_events_files']=len(ev); o['events_example']=ev[0] if ev else None
    o['events_head']=get(ev[0],4000) if ev else None
    o['readme']=None
    for k,_ in keys:
        if re.fullmatch(ds+r'/README(\.md|\.txt|\.rst)?',k,re.I): o['readme']=get(k,8000); break
    o['participants_head']=get(ds+'/participants.tsv',3000) if ds+'/participants.tsv' in ks else None
    side=[k for k,_ in keys if re.search(r'_(eeg|meg|ieeg)\.json$',k)]
    o['sidecar']=get(side[0],6000) if side else None
    o['sample_data']=data[0] if data else None
    o['largest_data']=max(data,key=lambda x:x[1]) if data else None
    o['smallest_data']=min(data,key=lambda x:x[1]) if data else None
    return o
R=json.load(open('results/survey1.json'))
ep=[r for r in R if set(r.get('mods',[]))&{'eeg','meg','ieeg'}]
out=[]
def safe(r):
    try: return one(r)
    except Exception as e: return {'ds':r['ds'],'error':repr(e)}
with ThreadPoolExecutor(16) as ex:
    for i,o in enumerate(ex.map(safe,ep)):
        out.append(o)
        if i%100==0: print(i,flush=True)
tmp='results/survey2.json.tmp'; json.dump(out,open(tmp,'w')); os.replace(tmp,'results/survey2.json'); print('done')
