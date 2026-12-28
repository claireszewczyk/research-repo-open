"""Post-hoc order audit only. Read pinned JSONL on stdin. Only aggregate results leave memory."""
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
    records=[]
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
        records.append((user,row['conversation_id'],0,shares,len(r)==4,all(r[k]['model_provider']!='aleph' for k in pair)))
    assert h.hexdigest()=='55ec67a194ca59d567b57acaeab813cb30abe801e73f9e495597a77ab674d638'
    assert counts['top_2']==353 and counts['both_empty']+counts['one_empty']==20
    assert len(records)==333 and len({x[0] for x in records})==275
    assert len({x[:3] for x in records})==len(records)
    return audit(records)

def analyze(rows):
    groups={k:defaultdict(list) for k in ('four','no_aleph','one_per_person')}
    for user,conversation,turn,shares,four,no_aleph in rows:
        if four: groups['four'][user].append(shares)
        if no_aleph: groups['no_aleph'][user].append(shares)
        groups['one_per_person'][user].append(shares)
    return {k:summarize(list(v.values()),k=='one_per_person') for k,v in groups.items()}

def audit(records):
    canonical=sorted(records,key=lambda x:x[:3])
    result=analyze(canonical)
    shuffled=[]
    for n in range(1,21):
        rows=canonical.copy()
        random.Random(SEED+n).shuffle(rows)
        shuffled.append(analyze(rows))
    ranges={}
    for k in result:
        def limits(values): return [min(values),max(values)]
        rs=[x[k] for x in shuffled]
        assert all((r['n'],r['people'])==(result[k]['n'],result[k]['people']) for r in rs)
        if k!='one_per_person': assert all(r['difference']==result[k]['difference'] for r in rs)
        ranges[k]=dict(estimate=limits([r['difference'] for r in rs]),
                       lower=limits([r['percentile95'][0] for r in rs]),
                       upper=limits([r['percentile95'][1] for r in rs]))
    return dict(canonical=result,shuffle_ranges=ranges,shuffles=shuffled)

if __name__=='__main__':
    print(json.dumps(run(sys.stdin.buffer),indent=2))
