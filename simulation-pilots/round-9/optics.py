from shared import np,save,avg
rng=np.random.default_rng(261203)
x,y=np.mgrid[-16:17,-16:17].reshape(2,-1)
r=x*x+y*y
target=(abs(x)<=10)&(abs(y)<=10)
far=(r>=169)&(r<=256)
assert target.sum()==441
X=np.column_stack([np.ones_like(x),x,y,x*x,y*y,x*y])
Z=np.column_stack([X,np.sin(x*np.pi/6),np.cos(x*np.pi/6)])
centers=np.array([[.5,-.25],[-.75,1],[1.5,.75],[-1.75,-1.5]])
def radius(cx,cy):
    return (x-cx)**2+(y-cy)**2
def source(d,w,f,k):
    q=d/(2*w**2)
    return (1-f)*np.exp(-q)+f*np.exp(-q/k**2)
shapes=[(0,1)]+[(f,k) for f in [.03,.10,.15] for k in [2,3,4]]
widths=np.arange(20,46)[:,None]/20
def fit(frame,xy,design,options=shapes,diagnose=False):
    chosen=np.empty(len(frame),int)
    out=np.empty(len(frame))
    q=np.linalg.qr(design)[0]
    for a,b in np.unique(xy,axis=0):
        ids=np.flatnonzero((xy[:,0]==a)&(xy[:,1]==b))
        d=radius(a,b)
        P=np.vstack([source(d,widths,f,k) for f,k in options])
        R=P-(P@q)@q.T
        norm=np.linalg.norm(R,axis=1)
        U=R/norm[:,None]
        assert abs(U@q).max()<1e-10
        score=frame[ids]@U.T
        j=score.argmax(axis=1)
        chosen[ids]=j//len(widths)
        flux=P[:,target].sum(axis=1)
        out[ids]=np.maximum(0,score.max(axis=1))*flux[j]/norm[j]
        # Direct full-design solve on one observation per center.
        a0=np.linalg.lstsq(np.column_stack([design,P[j[0]]]),frame[ids[0]],rcond=None)[0][-1]
        assert np.isclose(out[ids[0]],max(0,a0)*flux[j[0]],atol=1e-6,rtol=1e-8)
    return (out,chosen) if diagnose else out
def refine(short,guess):
    points=guess.copy()
    corrected=short-short[:,far].mean(axis=1)[:,None]
    for _ in range(4):
        weight=np.exp(-radius(points[:,0,None],points[:,1,None])/(2*2.2**2))*corrected
        assert weight.sum(1).min()>0
        points=(weight@np.column_stack([x,y]))/weight.sum(1)[:,None]
    return np.rint(points*4)/4
