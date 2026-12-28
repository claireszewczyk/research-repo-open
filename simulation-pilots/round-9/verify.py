from shared import np,save
import csv
def read(path):
    with open(path+'.csv') as f:return list(csv.DictReader(f))
out=[]
for row in read('A'):
    p,rho=map(float,(row['p'],row['rho']))
    n=int(row['n'])
    agree=.625+.375*rho
    both=.5625+.1875*rho
    wrong=.0625+.1875*rho
    up=both*p*p+wrong*(1-p)**2
    down=wrong*p*p+both*(1-p)**2
    # joint count of agreements and cross score in {-1,0,1} per item
    pmf=np.zeros((n+1,2*n+1))
    pmf[0,n]=1
    for _ in range(n):
        z=pmf*(1-agree)
        z[1:,1:]+=pmf[:-1,:-1]*up
        z[1:,:-1]+=pmf[:-1,1:]*down
        z[1:]+=pmf[:-1]*(agree-up-down)
        pmf=z
    assert abs(pmf.sum()-1)<1e-11
    a=np.maximum(np.arange(n+1)[:,None]/n,.625)
    c=.25+.5/(1+np.sqrt((a-.5)/(a+.5)))
    x=np.arange(2*n+1)[None,:]/(2*n)
    def prob(bound):return (pmf*(x<bound-1e-12)).sum()
    old,fit,margin=prob(.625),prob(c),prob(c-.03)
    assert abs(old-float(row['exact_old']))<1e-11
    se=np.sqrt(fit*(1-fit)/50000)
    assert abs(fit-float(row['flag_fit']))<6*se+6/50000
    g=float(row['gain_if_discount_pp'])
    out.append([p,rho,n,old,fit,margin,g*old,g*fit,g*margin,g*(margin-fit)])
save('A_exact','p rho n old fit margin old_pp fit_pp margin_pp margin_minus_fit_pp',out)
B={(float(t['fp']),float(t['fn']),t['rule']):t for t in read('B')}
out=[]
for (fp,fn,rule),t in B.items():
    assert int(t['extra'])==int(t['repeats'])+int(t['triples'])
    assert int(t['receipt_extra'])==0
    if rule=='instant':assert int(t['extra'])==0
    for key in ['extra','miss5']:
        assert int(t[key])==int(B[fp,0,rule][key])+int(B[0,fn,rule][key])-int(B[0,0,rule][key])
    if rule!='missing':continue
    N=int(t['N'])
    common=.9*.02*.9*.98*.75/1.25
    add=fp*.1*.1*common
    sub=fn*.9*(.02*.1+.98*.1*(5/9)*.55)*common
    net=N*(add-sub)
    se=np.sqrt(N*(add+sub-(add-sub)**2))
    obs=int(t['miss5'])-int(B[0,0,rule]['miss5'])
    assert abs(obs-net)<=4*se
    out.append([fp,fn,N*add,N*sub,net,obs,se,(obs-net)/se if se else 0])
save('B_exact','fp fn expected_added expected_saved expected_net observed_net se_total z',out)
boot=np.random.default_rng(291214)
out=[]
for dataset in ['C','C_stress']:
    scenes=read(dataset+'_scenes')
    for t in read(dataset):
        a=[u for u in scenes if u['profile']==t['profile'] and u['group']==t['group']]
        n=int(t['n'])
        assert len(a)==n
        def col(k):return np.array([float(v[k]) for v in a])
        assert np.allclose(col('fit_q'),1+.2*np.stack([col('score'+str(j)) for j in range(10,21,2)],1).argmax(1))
        for key in ['circ','fit','known']:
            assert np.isclose(np.median(abs(col(key))),float(t[key]))
            assert (abs(col(key))>20).sum()==int(t[key+'20'])
        if dataset=='C':continue
        latent=np.stack([col(key) for key in ['id','pos','width','theta','ratio']])
        errs=abs(np.stack([col('circ'),col('fit')],1))
        if t['group']=='center':
            fixed=latent;ref=errs
        else:
            assert np.array_equal(fixed,latent)
            ix=(boot.integers(0,100,(2000,4,100))+100*np.arange(4)[None,:,None]).reshape(2000,n)
            def compare(z):
                md=np.median(z,axis=-2)
                return np.stack([md[...,1],md[...,1]-md[...,0],(z[...,1]>20).sum(-1)],-1)
            change=compare(errs)-compare(ref)
            ci=np.quantile(compare(errs[ix])-compare(ref[ix]),[.025,.975],axis=0)
            for j,k in enumerate(['median_pp','fit_minus_circ_pp','over20_count']):
                out.append([t['profile'],k,change[j],*ci[:,j]])
save('C_change','profile metric offset_minus_center lo95 hi95',out)
print('Checks passed')
