"""PRISM v1-3. Read pinned JSONL on stdin. Only aggregate results leave memory."""
import random,sys,json,hashlib,statistics
from fractions import Fraction
from collections import defaultdict,Counter
from metric import exclusive,tokens

SEED=20261221
def summarize(groups,one=False):
    rng=random.Random(SEED)
    groups=[([rng.choice(g)] if one else g) for g in groups]
    flat=[x for g in groups for x in g]
    n=len(flat)
    a,b=[sum(col,Fraction())/n for col in zip(*flat)]
    clusters=[(float(sum(x-y for x,y in g)),len(g)) for g in groups]
    rng=random.Random(SEED)
    boot=[]
    for _ in range(10000):
        draws=rng.choices(clusters,k=len(clusters))
        boot.append(sum(x for x,k in draws)/sum(k for x,k in draws))
    cuts=statistics.quantiles(boot,n=40,method='inclusive')
    return dict(n=n,people=len(groups),continued=float(a),rival=float(b),difference=float(a-b),
                percentile95=[cuts[0],cuts[-1]],positive=sum(x>y for x,y in flat),
                negative=sum(x<y for x,y in flat),equal=sum(x==y for x,y in flat))

def run(stream):
    h=hashlib.sha256()
    sets={k:defaultdict(list) for k in ['primary','four','no_aleph']}
    counts=Counter()
    for line in stream:
        h.update(line)
        row=json.loads(line)
        hist=row['conversation_history']
        r=[m for m in hist if m['turn']==0 and m['role']=='model']
        top=max(m['score'] for m in r)
        pair=[i for i,m in enumerate(r) if m['score']==top]
        counts['top_'+str(len(pair))]+=1
        if len(pair)!=2: continue
        assert sum(m['if_chosen'] for m in r)==1
        i,j=sorted(pair,key=lambda k:not r[k]['if_chosen'])
        assert r[i]['if_chosen']
        opener,=[m['content'] for m in hist if m['turn']==0 and m['role']=='user']
        words=exclusive(opener,[m['content'] for m in r])
        if not words[i] or not words[j]:
            counts['both_empty' if not words[i] and not words[j] else 'one_empty']+=1
            continue
        follow,=[m['content'] for m in hist if m['turn']==1 and m['role']=='user']
        assert follow.strip() not in ('','EMPTY STRING')
        f=tokens(follow)
        shares=tuple(Fraction(len(words[k]&f),len(words[k])) for k in (i,j))
        user=row['user_id']
        sets['primary'][user].append(shares)
        if len(r)==4: sets['four'][user].append(shares)
        if all(r[k]['model_provider']!='aleph' for k in pair): sets['no_aleph'][user].append(shares)
    assert h.hexdigest()=='55ec67a194ca59d567b57acaeab813cb30abe801e73f9e495597a77ab674d638'
    assert counts['top_2']==353 and counts['both_empty']+counts['one_empty']==20
    assert len(sets['primary'])>=150 and sum(map(len,sets['primary'].values()))>=200
    results={k:summarize(list(v.values())) for k,v in sets.items()}
    results['one_per_person']=summarize(list(sets['primary'].values()),True)
    return dict(counts=counts,results=results)

if __name__=='__main__':
    assert summarize([[(Fraction(1),Fraction(0))]])['percentile95']==[1.,1.]
    print(json.dumps(run(sys.stdin.buffer),indent=2))
