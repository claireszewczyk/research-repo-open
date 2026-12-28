"""v2 before outcomes. Stream the Phase 1 pinned public file. Emit aggregates only."""
import sys, json, hashlib, math
from collections import Counter
from metric import tokens

def exact(a,b):
    n=a+b
    return min(1.,2*sum(math.comb(n,k) for k in range(min(a,b)+1))/2**n)

def holm(p):
    out={}
    prev=0
    for i,k in enumerate(sorted(p,key=p.get)):
        prev=out[k]=min(1,max(prev,(len(p)-i)*p[k]))
    return out

def balance(stream):
    signs={'characters':Counter(),'distinct_content_words':Counter()}
    categories={}
    h=hashlib.sha256()
    n=0
    for line in stream:
        h.update(line)
        replies=[m for m in json.loads(line)['conversation_history'] if m['turn']==0 and m['role']=='model']
        top=max(m['score'] for m in replies)
        tied=[m for m in replies if m['score']==top]
        if len(tied)!=2: continue
        assert sum(m['if_chosen'] for m in tied)==1
        a,b=sorted(tied,key=lambda m:not m['if_chosen'])
        n+=1
        for key,f in [('characters',len),('distinct_content_words',lambda s:len(tokens(s)))]:
            d=f(a['content'])-f(b['content'])
            signs[key]['longer' if d>0 else 'shorter' if d<0 else 'same']+=1
        for key in ['model_name','model_provider']:
            for m in (a,b):
                c=categories.setdefault(key+' '+m[key],Counter())
                if a[key]==b[key]:
                    if m is a: c['both']+=1
                else: c['chosen_only' if m is a else 'rival_only']+=1
    assert n==353 and h.hexdigest()=='55ec67a194ca59d567b57acaeab813cb30abe801e73f9e495597a77ab674d638'
    p={key:exact(c['longer'],c['shorter']) for key,c in signs.items()}
    for c in categories.values(): c['p']=exact(c['chosen_only'],c['rival_only'])
    p['identity']=min(1,len(categories)*min(c['p'] for c in categories.values()))
    adjusted=holm(p)
    return dict(pairs=n,signs=signs,categories=categories,p=p,holm=adjusted,gate='FAIL' if min(adjusted.values())<=.05 else 'PASS')

if __name__=='__main__':
    assert exact(0,0)==exact(2,2)==1 and exact(0,6)==.03125 and exact(5,1)==.21875
    assert holm(dict(a=.01,b=.011,c=.7))==dict(a=.03,b=.03,c=.7)
    print(json.dumps(balance(sys.stdin.buffer),indent=2,sort_keys=True))
