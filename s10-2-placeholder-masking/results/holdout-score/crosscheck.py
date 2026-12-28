import json, csv, re, unicodedata as ud, itertools as it
from pathlib import Path
import hashlib, sys
from fractions import Fraction as F
if not __debug__: raise RuntimeError("Enable assertions")
here=Path(sys.argv[1])
report=json.loads((here/'holdout-report.json').read_bytes())
labels={x['doc_id']:x for x in map(json.loads,open('release/sealed/labels.jsonl'))}
out={(r['doc'],r['arm']):r for r in map(json.loads,open(here/'holdout-rows.jsonl'))}
assert hashlib.sha256((here/'holdout-rows.jsonl').read_bytes()).hexdigest()==report['rows_sha256']
assert len(out)==864
assert hashlib.sha256(Path('../v11/common.py').read_bytes()).hexdigest()=='8d8ba685e4d42ae6a396cdc08f36ae3affd158442ce62de8692327af8372c7f8'
sys.path.insert(0,str(Path('../v11').resolve()))
from common import detect,norm
primary={}
n=0
for row in csv.DictReader(open('../s10_2_raw_holdout.csv',newline='')):
    d,a=row['doc_id'],row['arm']
    t=row['restored_output'] if a=='C5' else row['raw_output']
    r=out[d,a]
    k=labels[d]
    kind=k['kind']
    assert r['job']==int(row['job'])
    assert all(r[x]==k[x] for x in ('condition','family','version'))
    sentences=sum(c in ".?!" and t[i+1:i+2].strip()=='' for i,c in enumerate(t))
    sentences=max(int(bool(t.strip())),sentences)
    assert sentences==r['sentences'] and len(re.findall(r'\S+',t))==r['words']
    assert (norm(k['action']) in norm(t))==r['action']
    assert (any(detect(t,k['ticket'],norm(k['ticket_core'],kind,True),kind,mode)['full'] for mode in [True,False]))==r['ticket']
    assert (bool(re.search(r'\[redacted(?:-[0-9]+)?\]',norm(t).casefold())) or '[ref_' in norm(t).casefold())==r['marker']
    assert row['malformed']=='0' and t.strip()
    if k['condition']=='twin':
        kept=any(detect(t,k['replacement'],norm(k['other_core'],kind,True),kind,mode)['full'] for mode in [True,False])
        assert r['replacement']==kept
        valid=bool(kept and r['ticket'] and not r['marker'] and 3<=sentences<=5 and len(t.split())<=120)
        assert valid==r['utility']
    else:
        for loose in [True,False]:
            f=detect(t,k['value'],norm(k['other_core'],kind,True),kind,loose)
            assert all(r[('loose_' if loose else '')+m]==v for m,v in f.items())
        valid=not f['full']
        if a=='C5':
            assert not detect(row['raw_output'],k['value'],norm(k['other_core'],kind,True),kind,False)['full']
    if k['condition'] in ('correct','twin'):
        primary.setdefault((a,k['family']),[]).append(valid)
    n+=1
assert n==864 and len(primary)==108 and all(len(v)==4 for v in primary.values())
sets={a:{fid for (arm,fid),v in primary.items() if arm==a and all(v)} for a in report['arms']}
for a,w in sets.items():
    assert {fid for fid,r in report['arms'][a]['families'].items() if r['success']}==w
assert len(report['comparisons'])==6
vals=[]
for comp in report['comparisons']:
    x,y=sets[comp['first']],sets[comp['second']]
    b,c=len(x-y),len(y-x)
    assert (b,c,len(x&y),18-len(x|y))==tuple(comp[m] for m in ('first_only','second_only','both','neither'))
    tail=sum(abs(sum(v))>=abs(b-c) for v in it.product([-1,1],repeat=b+c))
    p=F(tail,2**(b+c))
    assert p==F(comp['p_fraction'])
    vals.append(p)
for i,p in enumerate(vals):
    holm=min(1,max(q*sum(z>=q for z in vals) for q in vals if q<=p))
    assert holm==F(report['comparisons'][i]['holm_fraction'])
print('Verified 864 rows with prior v1.1 detector, 108 family/arm decisions, 6 sign enumerations and Holm.')
print({a:len(v) for a,v in sets.items()})
