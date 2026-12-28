import csv,statistics as st,collections,ast,random
rows=list(csv.DictReader(open('maps.csv')))
assert len(rows)==7200
groups=collections.defaultdict(list)
pairs=collections.defaultdict(dict)
for r in rows:
 k,m,p=r['setting'],r['mode'],r['policy']
 groups[k,m,p].append(r)
 pairs[k,r['seed']][m,p]=int(r['largest'])
 assert int(r['surviving'])==60+int(r['threatened_protected'])
with open('summary.csv','w') as f:
 w=csv.writer(f)
 w.writerow(['setting','mode','policy','variable','mean','median'])
 for k,g in groups.items():
  assert len(g)==200
  for col in list(rows[0])[4:]:
   x=[float(r[col]) for r in g]
   w.writerow([*k,col,st.mean(x),st.median(x)])
   if k[0]=='primary' and col in ['largest','threatened_protected','isolated_protected']: print(k[1:],col,st.mean(x),st.median(x))
with open('contrasts.csv','w') as f:
 w=csv.writer(f);w.writerow(['setting','cluster_gap','shuffle_gap','mean_difference','median_difference'])
 for k in sorted(set(x[0] for x in pairs)):
  a,b=([d[m,'bridge']-d[m,'shade'] for (setting,_),d in pairs.items() if k==setting] for m in ['cluster','shuffle'])
  diff=[x-y for x,y in zip(a,b)]
  w.writerow([k,st.mean(a),st.mean(b),st.mean(diff),st.median(diff)])
  if k=='primary':
   rng=random.Random(820000)
   means=sorted(sum(rng.choices(diff,k=200))/200 for _ in range(10000))
   assert (st.mean(diff),means[249],means[9749])==ast.literal_eval(open('primary.txt').read())
