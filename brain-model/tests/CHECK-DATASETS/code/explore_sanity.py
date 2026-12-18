# EXPLORATORY (not pre-registered): 200 permutations floor p at 1/201, so Holm over 19 tests cannot reach 0.05.
# Normal approximation to each permutation null (sd from mean and 95th percentile), then Holm.
import json, glob, math, csv
out=[]
for f in glob.glob('DATA_DIR/check/results/spot/*.json'):
    r=json.load(open(f)); s=r.get('sanity') or {}
    if not s.get('eligible'): continue
    ba,m,q=s['bal_acc'],s['null_mean'],s['null_95']
    sd=max((q-m)/1.645,1e-3); z=(ba-m)/sd; p=0.5*math.erfc(z/math.sqrt(2))
    out.append([r['id'],'|'.join(s['classes']),ba,m,q,round(z,1),p])
out.sort(key=lambda x:x[6]); n=len(out); run=0
for i,x in enumerate(out):
    run=max(run,min(1,(n-i)*x[6])); x.append(run)
with open('DATA_DIR/check/results/label_sanity_exploratory.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['id','classes','bal_acc','null_mean','null_95','z_approx','p_normal_approx','p_holm_approx']); w.writerows(out)
print('exploratory Holm pass', sum(x[7]<0.05 for x in out),'/',n)
for x in out: print(f"{x[0]:28s} {x[1][:40]:40s} ba={x[2]} null95={x[4]} z={x[5]} holm={x[7]:.2g}")
