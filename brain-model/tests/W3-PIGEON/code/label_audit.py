"""Label-only audits: (1) Rayleigh test of state onsets modulo the 60-s sound schedule, per session;
(2) byte-identical label files across sessions. Writes JSON."""
import glob,re,sys,json,hashlib,collections,numpy as np
META,OUT=sys.argv[1],sys.argv[2]; res={'rayleigh_60s':{},'identical_files':[]}
for st in ['BEO','LEO','REO','NREM']:
    for f in sorted(glob.glob(f'{META}/derivatives__*task-sleep_events-{st}.txt')):
        t=open(f).read().strip()
        if not t: continue
        on=np.loadtxt(f,ndmin=2)[:,0]
        if len(on)<5: continue
        n=len(on); R=float(abs(np.exp(2j*np.pi*(on%60)/60).mean())); Z=n*R**2
        p=float(max(np.exp(-Z)*(1+(2*Z-Z**2)/(4*n)-(24*Z-132*Z**2+76*Z**3-9*Z**4)/(288*n**2)),0))
        res['rayleigh_60s'][re.search(r'(sub-\d+_ses[-_]\d+)',f).group(1)+'_'+st]=dict(n=n,R=round(R,3),p=p)
h=collections.defaultdict(list)
for f in glob.glob(f'{META}/derivatives__*events-*.txt'):
    b=open(f,'rb').read()
    if b.strip(): h[hashlib.md5(b).hexdigest()].append(f.split('__')[-1])
res['identical_files']=[v for v in h.values() if len(v)>1]
for st in ['BEO','NREM']:
    r=[v for k,v in res['rayleigh_60s'].items() if k.endswith(st)]
    res[f'summary_{st}']=dict(sessions=len(r),locked_p_lt_0_01=sum(v['p']<0.01 for v in r))
json.dump(res,open(OUT,'w'),indent=1); print(json.dumps({k:v for k,v in res.items() if k!='rayleigh_60s'}))
