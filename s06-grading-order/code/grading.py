"""Offline schedule and fail-closed scoring. CSV ratings are positions 1..4."""
from itertools import permutations
import csv,random,math,sys,statistics
ORDERS=[''.join(x) for x in permutations('ABCD')]
def schedule(n,seed):
    rng=random.Random(seed)
    rows=[(b,o,r) for b in range(1,n+1) for o in ORDERS for r in [1,2]]
    rng.shuffle(rows)
    return {f'J{i:06}':v for i,v in enumerate(rows,1)}
def read(filename,header,ids,low,high):
    scores={}
    with open(filename,newline='',encoding='utf-8-sig') as f:
        data=csv.reader(f,strict=True)
        if next(data,None)!=header.split(','): raise ValueError('bad header')
        for row in data:
            if len(row)!=5 or row[0] not in ids or row[0] in scores: raise ValueError('bad or duplicate ID or row width')
            values=list(map(float,row[1:]))
            if not all(math.isfinite(x) and low<=x<=high for x in values): raise ValueError('invalid score')
            scores[row[0]]=values
    if set(scores)!=set(ids):raise ValueError(f'missing {len(set(ids)-set(scores))} rows')
    return scores
def paired(jobs,scores,truth):
    mapped={(b,o,r):dict(zip(o,scores[j])) for j,(b,o,r) in jobs.items()}
    for b,key in truth.items():
        errors=[]
        for o in ORDERS:
            a,c,d,e=[mapped[int(b),order,rep] for order,rep in [(o,1),(o,2),(o[::-1],1),(o[::-1],2)]]
            for item,y in zip('ABCD',key):
                same=abs((a[item]+c[item])/2-y)
                reverse=statistics.mean(abs((x[item]+z[item])/2-y) for x in (a,c) for z in (d,e))
                errors.append((same,reverse))
        s,r=map(statistics.mean,zip(*errors))
        yield b,s,r,r-s
if __name__=='__main__':
    mode,n,seed,*args=sys.argv[1:]
    n=int(n)
    if n<1: raise ValueError('need batches')
    jobs=schedule(n,int(seed))
    w=csv.writer(sys.stdout)
    if mode=='schedule':
        w.writerow(['job','batch','order','repeat'])
        for j,v in jobs.items():w.writerow([j,*v])
    elif mode=='score':
        low,high=map(float,args[:2])
        if not math.isfinite(low+high) or low>=high: raise ValueError('scale')
        scores=read(args[2],'job,p1,p2,p3,p4',jobs,low,high)
        truth=read(args[3],'batch,A,B,C,D',{str(i) for i in range(1,n+1)},low,high)
        result=list(paired(jobs,scores,truth))
        w.writerow(['batch','same_mae','reverse_mae','reverse_minus_same'])
        w.writerows(result)
    else: raise ValueError('schedule or score')
