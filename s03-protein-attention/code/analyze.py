import json,itertools,math
from fractions import Fraction
from pathlib import Path
def ranks(a):
    return [sum((x>y)-(x<y) for y in a) for x in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def test(rows,full=False):
    a,b=map(ranks,zip(*rows))
    den=math.sqrt(dot(a,a)*dot(b,b))
    if not den:
        assert not full
        return None
    d=dot(a,b)
    if full:
        n=sum(dot(a,z)<=d for z in itertools.permutations(b))
        return d/den,n,n/40320
    return d/den
data=json.loads(Path('counts.json').read_text())
assert len(data)==8
versions={r[k]['release'] for r in data.values() for k in ('total','labeled')}
assert len(versions)==1 and None not in versions
rows=[]
print('Science 3 | Private aggregate results | UniProtKB', versions.pop())
print('Species | papers | labeled | entries | percent | rho excluding species')
for name,r in data.items():
    p,l,n=[r[k]['count'] for k in ('papers','labeled','total')]
    assert p>=0 and 0<=l<=n and n>0
    rows.append((p,Fraction(l,n)))
for i,(name,r) in enumerate(data.items()):
    print(name,rows[i][0],r['labeled']['count'],r['total']['count'],round(float(rows[i][1])*100,3),test(rows[:i]+rows[i+1:]),sep=' | ')
print('rho, extreme permutations of 40320, one-sided p:',test(rows,True))
