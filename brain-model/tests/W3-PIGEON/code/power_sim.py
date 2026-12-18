"""Synthetic power simulation for UBM+HAND vs HAND (NREM vs eyes-open wake), using only the
real per-pigeon window/bout counts from label_census.json. No BOLD data, no outcomes.
Model: per window, two classifier scores (HAND, UBM+HAND) = class shift + bout random effect + noise,
noise correlated rho between the two models. Shifts set so HAND AUC=a0 and combined AUC=a0+delta
(window-level, before bout clustering). Pigeon-level heterogeneity of delta: SD tau_p.
Test A (within-pigeon): one-sided paired t-test over eligible pigeons of per-pigeon AUC difference.
Test B (pooled LOPO-style): pooled AUC difference, pigeon-stratified bout bootstrap, one-sided 95%.
"""
import json,sys,numpy as np
from scipy.stats import norm,ttest_1samp
from sklearn.metrics import roc_auc_score
rng=np.random.default_rng(62)
def sim_pigeon(nw,bw,nn,bn,a0,delta,rho,icc,rng):
    d0=np.sqrt(2)*norm.ppf(a0); d1=np.sqrt(2)*norm.ppf(min(a0+delta,0.999))
    def cls(n,b,y):
        b=max(b,1); bid=rng.integers(0,b,n)
        cov=[[1,rho],[rho,1]]
        be=rng.multivariate_normal([0,0],cov,b)*np.sqrt(icc)
        we=rng.multivariate_normal([0,0],cov,n)*np.sqrt(1-icc)
        e=be[bid]+we
        return np.c_[e[:,0]+d0*y,e[:,1]+d1*y],bid
    sw,bw_id=cls(nw,bw,1); sn,bn_id=cls(nn,bn,0)
    return sw,bw_id,sn,bn_id
def run(counts,a0,delta,rho=0.8,icc=0.5,tau=0.02,nsim=300,nboot=200,nrem_cap=150):
    elig=[p for p in counts.values() if p['wake_windows']>=5 and p['nrem_windows']>=5]
    if len(elig)<2: return dict(n_pigeons=len(elig),powerA=None,powerB=None)
    hitA=hitB=0; dA=[]
    for s in range(nsim):
        per=[];pool=[]
        for i,p in enumerate(elig):
            dp=delta+rng.normal(0,tau)
            nn=min(p['nrem_windows'],nrem_cap); bn=min(p['nrem_bouts'],nn)
            sw,bwi,sn,bni=sim_pigeon(p['wake_windows'],p['wake_bouts'],nn,bn,a0,dp,rho,icc,rng)
            y=np.r_[np.ones(len(sw)),np.zeros(len(sn))]; S=np.r_[sw,sn]
            per.append(roc_auc_score(y,S[:,1])-roc_auc_score(y,S[:,0]))
            pool.append((y,S,np.r_[bwi,bni+10000]+i*100000))
        per=np.array(per); dA.append(per.mean())
        if len(per)>=2 and per.std()>0:
            t=ttest_1samp(per,0,alternative='greater'); hitA+=t.pvalue<0.05
        y=np.concatenate([q[0] for q in pool]); S=np.concatenate([q[1] for q in pool]); g=np.concatenate([q[2] for q in pool])
        ug,inv=np.unique(g,return_inverse=True); idx=[np.where(inv==k)[0] for k in range(len(ug))]
        bs=[]
        for b in range(nboot):
            pick=rng.integers(0,len(ug),len(ug)); ii=np.concatenate([idx[k] for k in pick])
            if y[ii].min()==y[ii].max(): continue
            bs.append(roc_auc_score(y[ii],S[ii,1])-roc_auc_score(y[ii],S[ii,0]))
        hitB+=np.percentile(bs,5)>0
    return dict(n_pigeons=len(elig),powerA=hitA/nsim,powerB=hitB/nsim,mean_sd_delta_hat=float(np.std(dA)))
if __name__=='__main__':
    census=json.load(open(sys.argv[1])); nsim=int(sys.argv[3]) if len(sys.argv)>3 else 200
    keys=sys.argv[4].split(',') if len(sys.argv)>4 else ['L12_BEO','L8_BEO','L12_BEO+LEO+REO','L8_BEO+LEO+REO']
    import zlib; rng=np.random.default_rng(zlib.crc32(','.join(keys).encode()))  # deterministic per key set
    out={}
    for key in keys:
        for delta in [0.0,0.02,0.04,0.08]:
            r=run(census[key],0.85,delta,nsim=nsim); out[f'{key}|delta={delta}']=r; print(key,delta,r,flush=True)
    # optimistic sensitivity: no bout clustering, no heterogeneity
    for delta in ([0.02] if 'L8_BEO+LEO+REO' in keys else []):
        r=run(census['L8_BEO+LEO+REO'],0.85,delta,icc=0.0,tau=0.0,nsim=nsim); out[f'L8_BEO+LEO+REO|delta={delta}|optimistic_icc0_tau0']=r; print('optimistic',r)
    json.dump(out,open(sys.argv[2],'w'),indent=1)
