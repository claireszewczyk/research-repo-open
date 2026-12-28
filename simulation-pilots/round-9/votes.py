from shared import np,save,avg
from itertools import product
rng=np.random.default_rng(291201)
rows=[]
def cutoff(a):
    a=np.clip(a,.625,1)
    return .25+.5*np.sqrt(a+.5)/(np.sqrt(a+.5)+np.sqrt(a-.5))
def win(score,total):
    return float(score*2>total)+.5*(score*2==total)
N=50000
for p,rho,n in product([.65,.7,.75,.85],[0,.25,.5,1],[25,100]):
    aa=.625+.375*rho
    R=(aa+.5)/2
    W=(aa-.5)/2
    gain=50*((1-p)**2*R-p**2*W)
    law=np.zeros(5); g=0
    for a,b,c,d in product([0,1],repeat=4):
        mass=p**(a+b)*(1-p)**(2-a-b)*[W,(1-aa)/2,R][c+d]
        law[(a==c)+(a==d)+(b==c)+(b==d)]+=mass
        g+=100*mass*(win(a+b+2*(c+d),6)-win(a+b+c+d,4))
    assert abs(g-gain)<1e-10 and abs(law.sum()-1)<1e-10
    pmf=np.array([1.])
    for _ in range(n):pmf=np.convolve(pmf,law)
    exact=pmf[np.arange(4*n+1)<2.5*n].sum()
    blocks=[]
    for _ in range(N//5000):
        a,b,c,d=rng.random((4,5000,n))<np.array([p,p,.75,.75])[:,None,None]
        d=np.where(rng.random(d.shape)<rho,c,d)
        cross=sum((v==w).sum(1) for v in (a,b) for w in (c,d))/(4*n)
        agree=(c==d).mean(1)
        blocks.append(np.column_stack([cross,agree,cross<.625,cross<cutoff(agree),cross<cutoff(aa)]))
    cross,agree,old,new,oracle=np.vstack(blocks).T
    assert abs(old.mean()-exact)<6*avg(old)[1]+6/N
    assert abs(cross.mean()-(.25+.5*p))<6*avg(cross)[1]
    rows.append([p,rho,n,N,cutoff(aa),gain,agree.mean(),cross.mean(),exact,old.mean(),new.mean(),oracle.mean(),*(v.mean()*gain for v in [old,new,oracle]),*avg((new-old)*gain)])
save('A','p rho n windows cutoff gain_if_discount_pp ref_agree cross exact_old flag_old flag_fit flag_oracle old_pp fit_pp oracle_pp delta_pp se_pp',rows)
