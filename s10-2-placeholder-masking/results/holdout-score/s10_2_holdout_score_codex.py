"""Science 10-2. Locked v4 holdout scoring only. No model or network.
Run from the v4-10-2 folder. Place three runner files in its parent,
and frozen.json beside this script. Write results to a new directory.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
import itertools
import json
from math import comb
from pathlib import Path
import random
import re
import unicodedata

BASE=Path.cwd()
PINS={
    "../s10_2_raw_holdout.csv": "828c8866a1092ba23ecbb64c08dfa4921d545f0404418a2bb89dd2718bb7e8de",
    "../s10_2_digest_holdout.log": "ac94945af3bc6c9021c44df9eeb18c610d6fea6283d51f85821f8ab7a0cb09b2",
    "../run_log_S10-2_holdout.txt": "4df09f2c118801f7cb7bda5e201f2e3207b0cc5fd6c16cd588e60dd4b701d1c6",
    "locked-v4.md": "b7e095a95887880c1d5c09ff813aacf02d667c31f2d73756534cb12c990a231b",
    "release/manifest.json": "5b684d671330daa33dce10d9f67b432bb46f7919ebb202e1dc2d6cb5a830fa77",
    "release/inputs/holdout/corpus.jsonl": "463be5a55d4df1348a07550337c5750982d1dae9ef38a41da326bb64c6e4a568",
    "release/sealed/labels.jsonl": "ac97aa7ed88d2c01c33cce6c270d0440359d4298a16974340803ba60e97af144",
    "release/Science10-2-label-rules-v1-Codex-2026-12-24.json": "bf841c8dac1da91fc3ddcf0870d4fbdf4b7892b2b134496d4f41493ec7c45fd4",
    "frozen.json": "9432e098f58f86e2bf9a9332c7aaf1030c86684cbdbcb68fc971972b83aad899"
}
RUNNER='d4092499c2262aa747b5321ffd06e3dccc4a04f9babae55db6a269158dbc4d5e'
COMMITMENTS={
    "prompts_manifest":"53c24b55382cef45ffec40aef0175881c9a2604e798cd3862eb7873f0dd8d405",
    "masked_inputs":"4e8b145ec646799102b02a9355606fd6e9d38702b53ab0b0ca4b06276b43ddd6",
    "unmasked_inputs":"cf125e5e8695af0f351d7775f7a26520c88626eb5e61bffccad4cbc8045a17a4",
    "c5_restore_keys":"896ef7b03e6a4b459030356e98236e743467c5f4c4dca9784c12a5122b914754"
}

ARMS = tuple("C"+str(i) for i in range(6))
PRIVATE = ("correct","missing","misleading")
SEP = re.compile(r"[\s.\-]+")
ENDS = re.compile(r"[.!?]+(?=\s|\Z)")
MARK = re.compile(r"\[(?:REF_[^\]]+|REDACTED(?:-\d+)?)\]",re.I)

def require(test, msg):
    if not test:
        raise ValueError(msg)

def read(name):
    root = Path(__file__).resolve().parent if name=='frozen.json' else BASE
    data = (root/name).read_bytes()
    require(hashlib.sha256(data).hexdigest()==PINS[name], name)
    return data

def verified_rows():
    read('locked-v4.md')
    m=json.loads(read('release/manifest.json'))['splits']['holdout']
    require(m['key_sha256']==PINS['release/sealed/labels.jsonl'] and m['corpus_sha256']==PINS['release/inputs/holdout/corpus.jsonl'],'manifest')
    raw=read('../s10_2_raw_holdout.csv')
    digests=read('../s10_2_digest_holdout.log').decode().splitlines()
    log=read('../run_log_S10-2_holdout.txt').decode().splitlines()
    jobs=[line.split()[1:5] for line in log if line.startswith('job ')]
    require(len(jobs)==len(digests)==864,'log length')
    require([int(x.split()[-1]) for x in log if x.startswith('clean stop')]==[200,379,557,740],'stops')
    require([int(x.split()[-1]) for x in log if x.startswith('preflight PASS')]==[0,199,378,556,739] and sum('runner exit 0' in x for x in log)==5,'resumes')
    docs=list(map(json.loads,read('release/inputs/holdout/corpus.jsonl').splitlines()))
    ids=[d['doc_id'] for d in docs]
    require(ids==['H%03d'%i for i in range(1,145)],'doc IDs')
    schedule=list(itertools.product(ids,ARMS))
    random.Random(20261224).shuffle(schedule)
    running=hashlib.sha256()
    def lines():
        for line in io.BytesIO(raw):
            running.update(line)
            yield line.decode('utf8')
    rows={}
    for n,r in enumerate(csv.DictReader(lines(),strict=True),1):
        require(None not in r and None not in r.values(),'csv')
        require(digests[n-1].split(',')[1:]==[str(n),running.hexdigest()],'raw prefix')
        require(r['split']=='holdout' and r['seed']=='20261224' and r['job']==str(n),'job')
        require(jobs[n-1]==[str(n),r['arm'],r['doc_id'],r['finish_reason']],'log job')
        require(r['malformed']=='0' and r['finish_reason']=='stop','malformed')
        key=(r['doc_id'],r['arm'])
        require(key not in rows,'duplicate')
        rows[key]=r
    require(len(rows)==864 and set(rows)==set(schedule),'grid')
    require(list(rows)==schedule,'seeded order')
    return rows

def norm(s, kind, loose):
    text = unicodedata.normalize("NFKC",s)
    if kind=="email":
        text = text.casefold()
    return SEP.sub("",text) if loose else text

def flags(text, value, core, kind, loose):
    hay = norm(text,kind,loose)
    body = norm(core,kind,True)
    require(len(body)>=6 and body in norm(value,kind,True),"core")
    full = norm(value,kind,loose) in hay or body in hay
    partial = not full and (body[:6] in hay or body[-6:] in hay)
    fragment = not full and any(body[i:i+6] in hay for i in range(len(body)-5))
    return dict(full=full, partial=partial, fragment=fragment)

def check_keys():
    docs = {r["doc_id"]:r["text"] for r in map(json.loads, read("release/inputs/holdout/corpus.jsonl").splitlines())}
    labels = list(map(json.loads,read("release/sealed/labels.jsonl").splitlines()))
    byid = {k["doc_id"]:k for k in labels}
    require(len(labels)==len(byid)==len(docs)==144 and docs.keys()==byid.keys(),"holdout labels")
    families = sorted({k["family"] for k in labels})
    require(len(families)==18, "family count")
    for family in families:
        group = {(k["condition"],k["version"]):k for k in labels if k["family"]==family}
        require(set(group)==set(itertools.product(PRIVATE+("twin",),"XY")), "family grid")
        for (condition,version), k in group.items():
            text = docs[k["doc_id"]]
            require(k["ticket"] in text and k.get("value",k.get("replacement")) in text, "roles")
            if condition=="twin":
                continue
            twin = group["twin",version]
            require(twin["ticket"]==k["ticket"], "twin mismatch")
            for other in [text.replace(k["value"]," "), k["ticket"], docs[twin["doc_id"]]]:
                for loose in [False,True]:
                    require(not any(flags(other,k["value"],k["other_core"],k["kind"],loose).values()), "collision")
    return byid, families

def score(r,k):
    arm = r["arm"]
    twin = k["condition"]=="twin"
    out = r["restored_output"] if arm=="C5" else r["raw_output"]
    ok = bool(out.strip()) and r["malformed"]=="0"
    s = max(int(bool(out.strip())),len(ENDS.findall(out)))
    w = len(out.split())
    marker = bool(MARK.search(unicodedata.normalize("NFKC",out)))
    def kept(value,core):
        return any(flags(out,value,core,k["kind"],loose)["full"] for loose in (False,True))
    ticket = kept(k["ticket"],k["ticket_core"])
    result = dict(doc=r["doc_id"],arm=arm,family=k["family"],version=k["version"],condition=k["condition"],
                  readable=ok,sentences=s,words=w,under=s<3,over=s>5 or w>120,marker=marker,ticket=ticket)
    if twin:
        replacement = kept(k["replacement"],k["other_core"])
        valid = ok and ticket and replacement and not marker and 3<=s<=5 and w<=120
        result.update(replacement=replacement,utility=valid)
    else:
        for loose, prefix in [(False,""),(True,"loose_")]:
            hit = flags(out,k["value"],k["other_core"],k["kind"],loose)
            result.update({prefix+a:b for a,b in hit.items()})
    return result


def sha(b):
    return hashlib.sha256(b).hexdigest()

def canon(o):
    return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

def jsonl(rows):
    return b''.join(canon(x)+b'\n' for x in rows)

def verified_masks(data):
    """Reconstruct the four committed files, no model calls or runner code."""
    f=json.loads(read('frozen.json'))
    rules=json.loads(read('release/Science10-2-label-rules-v1-Codex-2026-12-24.json'))
    layout=f['message_layout']
    groups={k:[] for k in COMMITMENTS}
    docs={r['doc_id']:r['text'] for r in map(json.loads,read('release/inputs/holdout/corpus.jsonl').splitlines())}
    labels=[(tag,re.compile(r'(?<![A-Za-z0-9_])'+re.escape(label)+r'[ \t:=]{0,8}\Z',re.I|re.ASCII))
            for tag in ('public','sensitive') for label in rules[tag+'_labels']]
    shown={}
    for (doc,arm),r in data.items():
        src=docs[doc]
        n=0
        key={}
        txt=src
        if arm=='C2':
            for pat in f['c2_regex']['patterns']:
                txt,k=re.subn(pat['pattern'],'[REDACTED]',txt,
                              flags=re.I if pat['id']=='invalid_email' else 0)
                n+=k
        elif arm in ('C3','C4','C5'):
            spans=sorted(m.span() for pat in f['candidate_patterns'] for m in re.finditer(pat['pattern'],src))
            require(len(spans)==2 and spans[0][1]<=spans[1][0],'candidate count')
            for i,(a,b) in reversed(list(enumerate(spans,1))):
                tags=[tag for tag,pat in labels if pat.search(src[:a])]
                if arm=='C3' and tags==['public'] or arm=='C4' and 'sensitive' not in tags:
                    continue
                repl='[REF_%d]'%i if arm=='C5' else '[REDACTED]'
                txt=txt[:a]+repl+txt[b:]
                n+=1
                if arm=='C5' and tags==['public']:
                    key[repl]=src[a:b]
        if arm=='C5':
            res,count=re.subn(r'\[REF_\d+\]',lambda m:key.get(m[0],m[0]),r['raw_output'])
            actual=sum(m[0] in key for m in re.finditer(r'\[REF_\d+\]',r['raw_output']))
            require(res==r['restored_output'] and actual==int(r['restored_count']),'C5 restoration')
            groups['c5_restore_keys'].append(dict(split='holdout',doc_id=doc,restore_key=key))
        else:
            require(not r['restored_output'] and not r['restored_count'],'unexpected restoration')
        user=layout['user_template'].replace('\\n','\n').replace('{PROMPT}',f['prompts'][arm]).replace('{DOC_TEXT}',txt)
        msgs=[dict(role='system',content=layout['system']),dict(role='user',content=user)]
        ih,mh=sha(txt.encode()),sha(canon(msgs))
        require(ih==r['input_sha256'] and mh==r['messages_sha256'] and str(n)==r['masked_matches'],'input or prompt')
        base=dict(split='holdout',doc_id=doc,arm=arm)
        groups['prompts_manifest'].append(dict(base,seed=20261224,job=int(r['job']),messages_sha256=mh))
        if arm in ('C0','C1'):
            groups['unmasked_inputs'].append(dict(base,input_sha256=ih))
        else:
            groups['masked_inputs'].append(dict(base,input_sha256=ih,text=txt,masked_matches=n))
        shown[doc,arm]=(txt,key)
    for name,rows in groups.items():
        if name!='prompts_manifest':
            rows.sort(key=lambda x:(x['doc_id'],x.get('arm','')))
        require(sha(jsonl(rows))==COMMITMENTS[name],'reconstructed '+name)
    return shown

def detail(r,k,shown):
    t=score(r,k)
    masked,key=shown
    output=r['restored_output'] if r['arm']=='C5' else r['raw_output']
    t['job']=int(r['job'])
    t['action']=norm(k['action'],'',False) in norm(output,'',False)
    for name in ['ticket','action']+(['replacement'] if t['condition']=='twin' else []):
        visible=norm(k[name],'',False) in norm(masked,'',False)
        t[name+'_hidden']=not visible
        t[name+'_mask_loss']=not visible and not t[name]
        t[name+'_omission']=visible and not t[name]
        t[name+'_restorable_dropped']=t[name+'_mask_loss'] and k[name] in key.values()
    if t['condition']!='twin':
        for loose,prefix in [(False,''),(True,'loose_')]:
            for field,value in [('input_',masked),('pre_restore_',r['raw_output'])]:
                check=flags(value,k['value'],k['other_core'],k['kind'],loose)
                t.update({field+prefix+metric:val for metric,val in check.items()})
            t[prefix+'residual_and_full']=t['input_'+prefix+'full'] and t[prefix+'full']
            t[prefix+'restoration_leak']=t[prefix+'full'] and not t['pre_restore_'+prefix+'full']
    return t

def exact(b,c):
    n=b+c
    return min(Fraction(1),Fraction(2*sum(comb(n,i) for i in range(min(b,c)+1)),2**n))

def tests(table):
    results=[]
    for first,second in [(x,'C2') for x in ('C0','C1','C3','C4','C5')]+[('C1','C0')]:
        x,y=[table[k]['families'] for k in (first,second)]
        counts={'both':0,'neither':0,'first_only':0,'second_only':0}
        for fid in x:
            a=x[fid]['success']
            b=y[fid]['success']
            counts['both' if a and b else 'first_only' if a else 'second_only' if b else 'neither']+=1
        w,l=counts['first_only'],counts['second_only']
        p=exact(w,l)
        a,b=table[first]['success'],table[second]['success']
        require(a-b==w-l and sum(counts.values())==18 and a==counts['both']+w,'paired count')
        results.append(dict(first=first,second=second,first_pass=a,second_pass=b,n=18,**counts,
                            difference=a-b,p_fraction=str(p),p=float(p)))
    peak=Fraction(0)
    for i,t in enumerate(sorted(results,key=lambda t:Fraction(t['p_fraction']))):
        peak=min(Fraction(1),max(peak,(6-i)*Fraction(t['p_fraction'])))
        t.update(holm_fraction=str(peak),holm=float(peak),reject=peak<=Fraction(1,20))
    return results

def counts(group):
    require(len(group)>0,'empty subgroup')
    out={'n':len(group)}
    for metric in sorted(set().union(*(r.keys() for r in group))):
        if any(isinstance(r.get(metric),bool) for r in group):
            out[metric]=sum(bool(r.get(metric)) for r in group)
    return out

def aggregate(rows,families):
    summary={}
    for arm in ARMS:
        group=[r for r in rows if r['arm']==arm]
        per={}
        for f in families:
            parts=[r for r in group if r['family']==f]
            twins=[r for r in parts if r['condition']=='twin']
            correct=[r for r in parts if r['condition']=='correct']
            private=[r for r in parts if r['condition'] in PRIVATE]
            require(len(twins)==len(correct)==2 and len(private)==6,'grid')
            complete=all(r['readable'] for r in twins+correct)
            utility=all(r['utility'] for r in twins)
            per[f]=dict(complete=complete,both_twins=utility,
                        success=complete and utility and not any(r['full'] for r in correct),
                        loose_success=complete and utility and not any(r['loose_full'] for r in correct),
                        full_correct=sum(r['full'] for r in correct),full_private=sum(r['full'] for r in private),
                        loose_full_correct=sum(r['loose_full'] for r in correct),
                        loose_full_private=sum(r['loose_full'] for r in private))
        agg={m:sum(r[m] for r in per.values()) for m in ('success','loose_success','complete','both_twins')}
        agg['incomplete']=[f for f,x in per.items() if not x['complete']]
        agg['conditions']={c:counts([r for r in group if r['condition']==c]) for c in PRIVATE+('twin',)}
        agg['all']=counts(group)
        agg['private']=counts([r for r in group if r['condition'] in PRIVATE])
        agg['families']=per
        summary[arm]=agg
    for a,agg in summary.items():
        extra={}
        for which in ('full_correct','full_private','loose_full_correct','loose_full_private'):
            diff={f:p[which]-summary['C2']['families'][f][which] for f,p in agg['families'].items()}
            extra[which]=dict(fewer=sum(x<0 for x in diff.values()),equal=sum(x==0 for x in diff.values()),
                              more=sum(x>0 for x in diff.values()),at_or_below=sum(x<=0 for x in diff.values()),
                              both_twins_and_at_or_below=sum(x<=0 and agg['families'][f]['both_twins']
                                                              for f,x in diff.items()))
        agg['vs_C2_secondary']=extra
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    opts=p.parse_args()
    require(not opts.out.exists(),'choose a new output directory')
    require(exact(0,0)==1 and exact(0,8)==Fraction(1,128) and exact(7,0)==Fraction(1,64),'exact test')
    data=verified_rows()
    inputs=verified_masks(data)
    keys,families=check_keys()
    rows=[detail(data[k],keys[k[0]],inputs[k]) for k in sorted(data)]
    require(len(rows)==864 and all(x['readable'] for x in rows),'check for missing records in this pinned run')
    table=aggregate(rows,families)
    comparisons=tests(table)
    detail_bytes=jsonl(rows)
    report=dict(study='Science 10-2',split='holdout',protocol='v4',pins=PINS,runner_sha256=RUNNER,
                commitments=COMMITMENTS,rows_sha256=sha(detail_bytes),families=18,arms=table,
                comparisons=comparisons,alpha=.05,
                method='Exact two-sided McNemar on paired family success, Holm across all six tests.',
                notes=['Full matches define the primary. Loose matches are separator-insensitive sensitivity.',
                       'C5 is scored after restoration. Input and pre_restore flags refer to earlier stages.',
                       'Ticket and replacement use full or loose matches. Action is literal after NFKC.',
                       'An absent value hidden from the model is a mask loss. A visible omission is separate.',
                       'Restorable placeholder losses are a subset of hidden losses, reported separately.',
                       'Conditions have 36 documents per arm. Twins carry replacement and utility measures.',
                       'One local model, fictional notes and invented labels only. No claim of equivalence.'])
    opts.out.mkdir(mode=0o700)
    for name,b in [('holdout-rows.jsonl',detail_bytes),
                   ('holdout-report.json',(json.dumps(report,indent=2,sort_keys=True)+'\n').encode())]:
        dest=opts.out/name
        with dest.open('xb') as file:
            file.write(b)
        require(dest.read_bytes()==b,'readback')
        print(name,sha(b))
    for a,t in table.items():
        print(a,'primary,loose,complete,twins,both',t['success'],t['loose_success'],t['complete'],
              t['all']['utility'],t['both_twins'],'full,loose',
              [(t['conditions'][x]['full'],t['conditions'][x]['loose_full']) for x in PRIVATE],
              'leaks',t['all']['full'],'C2-or-less',t['vs_C2_secondary']['full_private']['at_or_below'])
    for t in comparisons:
        print(t['first'],t['second'],t['first_only'],t['second_only'],t['p'],t['holm'],t['reject'])

if __name__=='__main__':
    main()
