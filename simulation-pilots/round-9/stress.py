from solver import *
from optics import far
rng=np.random.default_rng(291213)
boot=np.random.default_rng(291214)
grid=np.arange(5,11)/5
raw=[];rows=[]
for name,f,k in [('Thick',.18,2.1),('Wide',.09,3.6)]:
 for group,n in [('center',400),('offset',400)]:
    m=n//4
    if group=='center':
        loc=np.repeat(centers,m,axis=0)
        guess=loc+np.array([[0,1],[1,0],[0,-1],[-1,0]])[rng.integers(0,4,n)]*.75
        w=rng.uniform(1.2,2,(n,1))
        theta=rng.uniform(0,180,n)
        q=rng.uniform(1.2,2,n)
    d=ellipse(loc[:,0,None],loc[:,1,None],q[:,None],theta[:,None]/45)
    shift=(group=='offset')*2*w*np.sqrt(q[:,None])
    phi=np.deg2rad(theta[:,None])
    dw=ellipse(loc[:,0,None]+shift*np.cos(phi),loc[:,1,None]+shift*np.sin(phi),q[:,None],theta[:,None]/45)
    signal=500*((1-f)*np.exp(-d/(2*w**2))+f*np.exp(-dw/(2*w**2*k**2)))
    truth=signal[:,target].sum(1)
    mu=signal+30+.4*x+.02*r
    def expose(t):
        return np.minimum(100,rng.poisson(t*mu)+rng.normal(0,2,mu.shape))
    short,long=expose(.1),expose(.9)
    mask=(r<=36)|(long>=100)
    frame=np.where(mask,short*10,long/.9)
    xy=refine(short,guess)
    dx=x-xy[:,0,None];dy=y-xy[:,1,None]
    wt=(short-short[:,far].mean(1)[:,None])*np.exp(-(dx*dx+dy*dy)/18)
    angle=np.degrees(np.arctan2((wt*2*dx*dy).sum(1),(wt*(dx*dx-dy*dy)).sum(1)))/2
    est=(np.rint(angle/15)*15)%180
    fits=[solve(frame,xy,mask,b,est/45 if b>1 else np.zeros(n)) for b in grid]
    scores=np.stack([a[2] for a in fits],1)
    flux=np.stack([a[0] for a in fits],1)
    ii=np.arange(n)
    picked=scores.argmax(1)
    known=abs(q[:,None]-grid).argmin(1)
    err=100*(np.stack([flux[:,0],flux[ii,known],flux[ii,picked]],1)/truth[:,None]-1)
    assert np.isfinite(err).all()
    # Brute-force independently refit every template for one scene per cell.
    s=np.where(mask[0],.2,1)
    def brute(b):
        P=bank(*xy[0],b,est[0]/45 if b>1 else 0)
        def one(p):
            H=np.column_stack([X,p])*s[:,None]
            coef,res,_,_=np.linalg.lstsq(H,frame[0]*s,rcond=None)
            assert coef[-1]>0
            return res[0],coef[-1]*p[target].sum()
        return min(map(one,P))
    value,b=min((brute(b),b) for b in grid)
    assert b==grid[picked[0]] and np.isclose(value[1],flux[0,picked[0]])
    med=np.median(abs(err),axis=0)
    ix=boot.integers(0,m,(2000,4,m))+np.arange(4)[None,:,None]*m
    bs=np.median(abs(err[ix.reshape(2000,n)]),axis=1)
    row=[name,group,n,*med,*(abs(err)>20).sum(0),np.median(abs(q-grid[picked])),(picked>0).sum(),(short>=100).sum()]
    for j in [0,1]:
        row.extend([med[2]-med[j],*np.quantile(bs[:,2]-bs[:,j],[.025,.975])])
    rows.append(row)
    print(name,group,med,flush=True)
    raw.extend([name,group,i,i//m,w[i,0],theta[i],est[i],q[i],grid[known[i]],grid[picked[i]],truth[i],*err[i],*scores[i]] for i in ii)
save('C_stress','profile group n circ known fit circ20 known20 fit20 med_ratio_err chose_ellipse short_clips diff_c lo_c hi_c diff_k lo_k hi_k',rows)
save('C_stress_scenes','profile group id pos width theta est ratio known_q fit_q target circ known fit score10 score12 score14 score16 score18 score20',raw)
