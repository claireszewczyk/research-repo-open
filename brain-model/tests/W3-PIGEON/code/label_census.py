"""Label-only census for ds004465 (no BOLD, no outcome). Counts usable windows per pigeon
for a given scan span L (s) and hemodynamic lag (s). Writes results/label_census.json."""
import glob,re,json,sys,collections,numpy as np
META=sys.argv[1]; OUT=sys.argv[2]
def load():
    rows=collections.defaultdict(dict)
    for f in glob.glob(f'{META}/derivatives__*task-sleep_events-*.txt'):
        m=re.search(r'(sub-\d+)_ses[-_](\d+)_task-sleep_events-(\w*)\.txt',f)
        if not m: continue
        sub,ses,st=m.groups(); txt=open(f).read().strip()
        rows[(sub,ses)][st or 'UNNAMED']=np.loadtxt(f,ndmin=2) if txt else np.zeros((0,3))
    return rows
def windows(a,L,lag=4.0):
    out=[]
    for on,du,_ in a:
        if not np.isfinite(du): continue
        t=on+lag
        while t+L<=on+du+lag+1e-9: out.append((t,on)); t+=L
    return out
if __name__=='__main__':
    rows=load(); res={}
    for L in [8,12,16,20]:
        for wake in ['BEO','BEO+LEO+REO']:
            per={}
            for (sub,ses),d in sorted(rows.items()):
                w=[];n=[]
                for st in wake.split('+'): w+=windows(d.get(st,np.zeros((0,3))),L)
                n=windows(d.get('NREM',np.zeros((0,3))),L)
                p=per.setdefault(sub,{'wake_windows':0,'wake_bouts':0,'nrem_windows':0,'nrem_bouts':0})
                p['wake_windows']+=len(w); p['wake_bouts']+=len(set(o for _,o in w))
                p['nrem_windows']+=len(n); p['nrem_bouts']+=len(set(o for _,o in n))
            res[f'L{L}_{wake}']=per
    json.dump(res,open(OUT,'w'),indent=1); print('ok')
