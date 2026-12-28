from shared import np,save
from collections import Counter
rng=np.random.default_rng(291202)
N=4000000
n=100000
tot=Counter(); contrasts=Counter(); examples={}
def queue(i,s,w,h):
    agenda=[(0.,1,0)]
    out=[]; seen=False
    while agenda:
        t,event,j=min(agenda)
        agenda.remove((t,event,j))
        if event==0:seen=True
        elif not seen:
            if event==1:
                if ready[j,i]:agenda.append((t+dur[j,i],2,j))
                if j<2:agenda.append((t+(s if j==0 else w if D[1,i] else 1),1,j+1))
            else:
                out.append((t,j))
                agenda.append((t+h*crash[j,i],0,j))
    return sorted(j for _,j in out),not out or out[0][0]>5
for offset in range(0,N,n):
    D=rng.random((3,n))<.9
    ready=D&(rng.random((3,n))>=.02)
    crash=rng.random((3,n))<.02
    slow=rng.random((3,n))<.1
    share=rng.random(n)<.5
    slow[2,share]=slow[0,share]
    fast=rng.uniform(.25,.75,(3,n))
    tail=rng.uniform(.75,2,(3,n));tail[0]=rng.uniform(1,10,n)
    lost=rng.random(n)<.2;late=rng.random(n)<.1
    dur=np.where(slow,tail,fast)
    dt=np.where(ready,dur,np.inf)
    ack=np.where(lost|crash[0],np.inf,dt[0]+2*late)
    blind=ready[0]&ready[1]&(ack>1)
    delayed=blind&(dt[0]<1)&late&~lost&~crash[0]
    overlap=blind&(dt[0]>1)
    u=rng.random(n)
    def simulate(s,w,h):
        t=dt+np.array([np.zeros(n),s,s+np.where(D[1],w,1)])
        seen=(t+h*crash).min(0)
        act=np.isfinite(t)&(t<=seen)
        count=act.sum(0)
        miss=t.min(0)>5
        extra=np.maximum(0,count-1)
        recovered=(~ready[0])&(count>0)
        early=act[0]&crash[0]&(dt[0]<1)&(count>1)
        assert np.array_equal(count==0,~ready.any(0))
        assert not extra[delayed].any()
        if h==0:assert not extra.any()
        return t,act,miss,extra,recovered,early,seen
    clean=simulate(1+D[0],2+.25*(~D[0]),2)
    for fp in [0,.05,.20]:
      for fn in [0,.05,.20]:
        report=D[0]^(u<np.where(D[0],fn,fp))
        for name in ['short','long','missing','first_only','second_only','instant']:
            s=1+(D[0] if name=='second_only' else report)
            extend={'short':np.zeros(n,bool),'long':np.ones(n,bool),'first_only':~D[0]}.get(name,~report)
            w=2+.25*extend
            h=0 if name=='instant' else 2
            t,act,miss,extra,recovered,early,seen=simulate(s,w,h)
            key=(fp,fn,name)
            count=act.sum(0)
            delta=np.vstack([miss,extra])-np.vstack(clean[2:4])
            if name=='short': short=np.vstack([miss,extra])
            for ref,dd in [('clean_missing',delta),('same_short',np.vstack([miss,extra])-short)]:
                for metric,z in zip(['miss5','extra'],dd):
                    contrasts[key+(ref,metric)]+=np.array([z.sum(),z@z,(z>0).sum(),(z<0).sum()])
            ids=np.unique(np.r_[np.arange(20),np.flatnonzero(delta.any(0)|(act!=clean[1]).any(0))[:100],np.flatnonzero(count==3)])
            for i in ids:assert queue(i,s[i],w[i],h)==(np.flatnonzero(act[:,i]).tolist(),miss[i])
            if name=='missing':
                # Post-trial verification: only this crossing can alter the deadline.
                crossed=(D[0]!=report)&(dt[0]>5)&D[1]&(~ready[1])&(dt[2]>1)&(dt[2]<=1.75)
                assert np.array_equal(delta[0],crossed*(2*report-1))
                for label,mask in [('receipt',delayed),('crash',early),('inflight',act[0]&act[1]&(dt[0]>s)),('recovered',recovered&~miss),('extra_up',delta[1]>0),('miss_up',delta[0]>0),('miss_down',delta[0]<0)]:
                    if label not in examples and mask.any():
                        i=np.flatnonzero(mask)[0]
                        examples[label]=[offset+i,fp,fn,int(D[0,i]),int(report[i]),ack[i],*t[:,i],*crash[:,i],*act[:,i],seen[i],*clean[0][:,i]]
            tot[key]+=np.array([(report!=D[0]).sum(),blind.sum(),delayed.sum(),overlap.sum(),(count==0).sum(),miss.sum(),(count>1).sum(),extra.sum(),(count==3).sum(),extra[delayed].sum(),recovered.sum(),(recovered&~miss).sum(),early.sum(),len(ids)])
save('B','fp fn rule N flipped blind receipt_only unfinished never miss5 repeats extra triples receipt_extra recovered recovered_by5 early_crash_repeats checks',[[*k,N,*v] for k,v in tot.items()])
save('B_pairs','fp fn rule baseline metric delta se_total worse better',[[*k,s,np.sqrt((ss-s*s/N)*N/(N-1)),w,i] for k,(s,ss,w,i) in contrasts.items()])
save('B_examples','case id fp fn delivered report receipt potential0 potential1 potential2 crash0 crash1 crash2 act0 act1 act2 seen clean0 clean1 clean2',[[k,*v] for k,v in examples.items()])
