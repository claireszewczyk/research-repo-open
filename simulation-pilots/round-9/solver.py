from optics import np,x,y,r,target,X,centers,source,radius,shapes,widths,refine,fit
from shared import save
from functools import lru_cache
def ellipse(a,b,q,t):
    c=np.cos(t*np.pi/4);s=np.sin(t*np.pi/4)
    dx=x-a;dy=y-b
    return (c*dx+s*dy)**2/q+q*(c*dy-s*dx)**2
@lru_cache(48)
def bank(a,b,q,t):
    d=ellipse(a,b,q,t)
    return np.vstack([source(d,widths,f,k) for f,k in shapes])
def solve(frame,xy,mask,q,angle):
    best=np.empty(len(xy));out=np.empty(len(xy));choice=np.empty(len(xy),int)
    groups={}
    for i,(a,b) in enumerate(xy):
        key=(a,b,float(angle[i]),np.packbits(mask[i]).tobytes())
        groups.setdefault(key,[]).append(i)
    for (a,b,t,_),ids in groups.items():
        P=bank(a,b,q,t)
        scale=np.where(mask[ids[0]],.2,1.)
        H=X*scale[:,None]
        orth=np.linalg.qr(H)[0]
        U=P*scale
        U-=(U@orth)@orth.T
        norm=np.linalg.norm(U,axis=1)
        score=(frame[ids]*scale)@(U/norm[:,None]).T
        j=score.argmax(1)
        choice[ids]=j
        best[ids]=np.maximum(score.max(1),0)
        out[ids]=np.maximum(score.max(1),0)*P[j][:,target].sum(1)/norm[j]
        direct=np.linalg.lstsq(np.column_stack([H,P[j[0]]*scale]),frame[ids[0]]*scale,rcond=None)[0][-1]
        assert np.isclose(out[ids[0]],max(0,direct)*P[j[0],target].sum(),rtol=1e-8)
    return out,choice,best
