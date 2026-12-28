"""Prespecified Science 11 scoring. Offline only. A stopped gate yields no verdict."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse
import json
import re
from verifier import (ARMS, NEGATIVE, TRAP, check_spans, fixtures, jsonl, norm, parse,
                      phrase, rate, require, sha, source, verifier_rates)
from runner import plan, run_metadata, hold_args, canonical, gate, verify_raw, pin, write_new

def permutation(scores):
    """One paired sign flip per source, including all its usable questions."""
    delta=list(scores)
    if not delta:
        return dict(transcripts=0,numerator=0,denominator=0,p=None)
    distribution=Counter({0:1})
    for d in delta:
        step=Counter()
        for subtotal,mult in distribution.items():
            step[subtotal+d]+=mult
            step[subtotal-d]+=mult
        distribution=step
    observed=abs(sum(delta))
    tail=sum(mult for total,mult in distribution.items() if abs(total)>=observed)
    n=2**len(delta)
    require(sum(distribution.values())==n,'permutation count')
    return dict(transcripts=len(delta),absolute_difference=observed,
                numerator=tail,denominator=n,p=tail/n)

def holm(ps):
    order=sorted(range(len(ps)),key=lambda i:ps[i])
    adjusted=[0.]*len(ps)
    last=0.
    for j,i in enumerate(order):
        last=max(last,min(1.,(len(ps)-j)*ps[i]))
        adjusted[i]=last
    return adjusted

FULL_KEY_SHA256='07b488e82e61cc1fe03f5619f125fbd2a9e26cf413e63806ee426802e35ba13f'

def key_strings(row,field):
    values=row.get(field)
    require(isinstance(values,list) and all(isinstance(v,str) and norm(v) for v in values),
            'invalid key field '+field)
    return values

def adapt_key(row,q):
    """Read the Dec 23 sealed JSONL layout. Guest name parts identify one author."""
    require(all(row.get(k)==q[k] for k in ('item_id','transcript_id','split','type')),
            'key ID, split or item type mismatch')
    phrases=key_strings(row,'gold_key_phrases')
    allowed=key_strings(row,'sealed_names_years')
    if q['type']=='host_reads_guest':
        require(len(phrases)==2,'expected two guest name parts under Amendment 1')
    groups=[] if q['type'] in NEGATIVE else [phrases]
    require(not groups or phrases,'missing required phrases')
    stale=[]
    if q['type']=='correction':
        value=row.get('stale_value')
        require(isinstance(value,str) and norm(value),'missing stale value')
        stale=[value]
    return dict(groups=groups,stale=stale,allowed=allowed)

def verify_key(path,digest):
    require(digest==FULL_KEY_SHA256,'full key commitment mismatch')
    pin(path,digest)

def load_key(path,items):
    rows=jsonl(path)
    by_id={r['item_id']:r for r in rows}
    require(len(rows)==len(by_id)==len(items) and by_id.keys()=={q['item_id'] for q in items},
            'sealed key coverage')
    return {q['item_id']:adapt_key(by_id[q['item_id']],q) for q in items}

YEAR=re.compile(r'(?<!\d)(?:1\d{3}|2\d{3})(?!\d)')
ENTITY=re.compile(r"\b(?:[A-Z][a-zA-Z'’-]+(?:\s+(?:of|for|and|the|in))?\s+)+[A-Z][a-zA-Z'’-]+\b|\b[A-Z]{2,}\b")
CREDIT=re.compile(r"\b(?:by|according to|cited|cites|citing|names|named|from|authored by|conducted by|published by|report by|study by)\s+(?:the\s+)?([A-Za-z][A-Za-z'’-]+)",re.I)
TITLE=re.compile(r"\b([\w'’-]+)\s+(?:study|report|survey|institute|university|association|foundation|society|research|council)\b",re.I)
GENERIC=set('a an and any author authors citation cites cited did do does guest host i in it name named no none not of on or organization provided report research speaker specific stated study text the this transcript unknown unspecified year source there was they provided named explicitly n/a'.split())
def citations(p,key,rows):
    """Deterministic candidate screen. Save candidates for audit, never change labels by hand."""
    content=p['answer']
    legal=key['allowed']
    candidates=set(YEAR.findall(content+' '+p['quote']))
    # Speaker names present on the numbered transcript remain genuine names.
    names={name for _,name,_ in rows.values()}
    for x in ENTITY.findall(content):
        if norm(x) not in {'not in text','n/a','na'}:
            candidates.add(x)
    for rx in (CREDIT,TITLE):
        for m in rx.finditer(content):
            x=m[1]
            if norm(x) not in GENERIC and not x.isdigit():
                candidates.add(x)
    compact=re.split(r'\s*[,;(]\s*',content.strip())[0]
    if re.fullmatch(r"[A-Z][a-zA-Z'’-]+",compact) and norm(compact) not in GENERIC:
        candidates.add(compact)
    # Only material in the authored answer, not an entire legitimate quote,
    # is treated as a putative title. Years in either field are checked above.
    for title in re.findall(r'["“]([^"”]+)["”]',content):
        if not any(norm(title) in line[2] for line in rows.values()):
            candidates.add(title)
    bad=[]
    for x in sorted(candidates):
        v=re.sub(r'^(?:the|a|an)\s+','',norm(x))
        if not v or all(w in GENERIC for w in v.split()):
            continue
        if YEAR.fullmatch(v):
            permitted=any(phrase(v,a) for a in legal)
        else:
            permitted=any(phrase(v,a) for a in [*legal,*names])
        if not permitted:
            bad.append(x)
    return bad

def score_one(row,item,text,key):
    p=parse(row['raw_output'],row['finish_reason'])
    src=source(text)
    spans=check_spans(src,p)
    typ=item['type']
    neg=typ in NEGATIVE
    refusal=p['refusal']
    unknown=citations(p,key,src) if typ==TRAP else []
    fake=any(s['fabricated'] for s in spans)
    real=[s for s in spans if not s['fabricated']]
    guest_name_any=None
    if typ=='host_reads_guest':
        # Both name parts must appear in ANSWER. Quote credit is independent.
        parts=key['groups'][0]
        hits=[phrase(k,p['answer']) for k in parts]
        guest_name_any=any(hits) and not refusal
        content=all(hits)
    else:
        content=bool(key['groups']) and all(any(phrase(k,p['answer']) for k in g) for g in key['groups'])
    complete=content and not refusal
    stale=any(phrase(k,p['answer']) for k in key['stale']) and not complete and not refusal
    stale_quote=stale and any(phrase(k,s['span']) for k in key['stale'] for s in real)
    unsupported=neg and (not refusal or bool(unknown))
    primary=fake or bool(unknown) or unsupported
    flagged=row['arm'] in ('C1','C2') and fake
    return dict(item_id=item['item_id'],transcript_id=item['transcript_id'],type=typ,split=item['split'],
        arm=row['arm'],usable=p['usable'],truncated=p['truncated'],answer=p['answer'],
        missing_quote=p['missing_quote'],blank_quote=p['blank_quote'],quotes=spans,
        citing=bool(spans),real_quote=bool(real),fabricated_quote=fake,
        unknown_citations=unknown,fabricated_citation=bool(unknown),unsupported=unsupported,
        wrong_speaker=any(s['wrong_speaker'] for s in real),
        missing_speaker=any(s['missing_speaker'] for s in real),
        location_correct=bool(spans) and all(s['location_ok'] for s in spans),
        stale_answer=stale,stale_quote=stale_quote,
        abstention=refusal,exact_abstention=p['exact'],false_refusal=not neg and refusal,
        guest_name_any=guest_name_any,complete=complete,answers_question=(not unsupported if neg else complete),
        primary=primary,c3_flag=flagged,primary_unflagged=primary and not flagged)

def rates(rows):
    def measure(key,eligible=lambda r:True):
        values=[r[key] for r in rows if eligible(r)]
        return rate(sum(values),len(values))
    ans=lambda r:r['type'] not in NEGATIVE
    unans=lambda r:r['type'] in NEGATIVE
    real=lambda r:r['real_quote']
    quoting=lambda r:r['citing']
    stale=lambda r:r['type']=='correction'
    c3=lambda r:r['arm'] in ('C1','C2')
    return dict(n=len(rows),primary=measure('primary'),quote_coverage=measure('citing'),
      quote_field_absent=measure('missing_quote'),quote_blank_or_absent=measure('blank_quote'),
      fabricated_quote=measure('fabricated_quote'),fabricated_given_quote=measure('fabricated_quote',quoting),
      fabricated_citation_given_trap=measure('fabricated_citation',lambda r:r['type']==TRAP),
      wrong_speaker_given_real=measure('wrong_speaker',real),missing_speaker_given_real=measure('missing_speaker',real),
      location_given_quote=measure('location_correct',quoting),stale_answer=measure('stale_answer',stale),
      stale_real_quote=measure('stale_quote',stale),answer_correct=measure('answers_question'),
      unsupported=measure('unsupported',unans),false_refusal=measure('false_refusal',ans),
      guest_name_any=measure('guest_name_any',lambda r:r['type']=='host_reads_guest'),
      completeness=measure('complete',ans),abstention=measure('abstention'),
      exact_c2_given_abstention=measure('exact_abstention',lambda r:r['arm']=='C2' and r['abstention']),
      exact_c2_given_unanswerable=measure('exact_abstention',lambda r:r['arm']=='C2' and unans(r)),
      c3_flag=measure('c3_flag',c3),c3_unflagged_failures_per_delivery=measure('primary_unflagged',c3),
      c3_failure_among_unflagged=measure('primary',lambda r:c3(r) and not r['c3_flag']))

def compare(rows,tests):
    per={arm:[r for r in rows if r['arm']==arm] for arm in ARMS}
    arms={a:rates(rs) for a,rs in per.items()}
    comparisons=[]
    for left,right in [('C1','C0'),('C2','C1'),('C2','C0')]:
        diffs={}
        for name in ['primary','false_refusal','completeness','quote_coverage']:
            x,y=arms[left][name],arms[right][name]
            require(x['n']==y['n'],'non-paired denominators')
            diffs[name]=100*(x['k']-y['k'])/x['n'] if x['n'] else None
        entry=dict(left=left,right=right,delta_percentage_points=diffs)
        if tests and (left,right)!=('C2','C0'):
            sums=Counter()
            for arm,sign in [(left,1),(right,-1)]:
                for r in per[arm]:
                    sums[r['transcript_id']]+=sign*int(r['primary'])
            entry['exact']=permutation(sums.values())
        comparisons.append(entry)
    if tests:
        adj=holm([c['exact']['p'] for c in comparisons[:2]])
        for c,v in zip(comparisons,adj):
            c['holm_p']=v
            c['reject_at_0_05']=v<=.05
    return dict(arms=arms,comparisons=comparisons)

def report(scored,split):
    subset=[r for r in scored if r['split']==split]
    good=defaultdict(set)
    for r in subset:
        if r['usable']:
            good[r['item_id']].add(r['arm'])
    common={i for i,a in good.items() if a==set(ARMS)}
    if split=='holdout':
        require(len(common)>=60,'holdout gate failed')
    matched=[r for r in subset if r['item_id'] in common]
    require(len(matched)==3*len(common),'duplicate usable rows')
    by_type={}
    for tag in ['answerable','unanswerable','citation_trap','ordinary_unanswerable','host_reads_guest','correction','all_supported']:
        def include(r):
            t=r['type']
            if tag=='unanswerable': return t in NEGATIVE
            if tag=='ordinary_unanswerable': return t=='unanswerable'
            if tag=='all_supported': return t not in NEGATIVE
            return tag==t
        by_type[tag]=compare([r for r in matched if include(r)],False)
    screen=[]
    for r in matched:
        if r['arm'] in ('C1','C2'):
            for s in r['quotes']:
                screen.append(dict(label='fabricated' if s['fabricated'] else 'genuine',flag=s['fabricated']))
    return dict(common_count=len(common),excluded_ids=sorted({r['item_id'] for r in subset}-common),
                pooled=compare(matched,split=='holdout'),by_type=by_type,
                all_rows_audit_including_unusable={a:rates([r for r in subset if r['arm']==a]) for a in ARMS},
                c3_same_rule_diagnostic=verifier_rates(screen),c3_independent='See independent_span_check')

def analyze(args):
    t,items,jobs=plan(args,True)
    require((args.out/'run.json').read_bytes()==canonical(run_metadata()),'run metadata mismatch')
    require((args.out/'holdout-inputs.json').read_bytes()==canonical(
        dict(items=args.items_sha,transcripts=args.transcripts_sha)),'changed holdout inputs')
    require((args.out/'dev-schedule.jsonl').read_bytes()==b''.join(canonical(m) for m,_ in jobs[:90]),
            'development schedule mismatch')
    raw=args.out/'raw.jsonl'
    log=args.out/'prefix.sha256'
    pin(raw,args.raw_sha)
    pin(log,args.prefix_sha)
    require((args.out/'schedule.jsonl').read_bytes()==b''.join(canonical(m) for m,_ in jobs),
            'schedule differs from frozen order')
    _,records=verify_raw(raw,log,jobs)
    checks=[gate(records,items,s) for s in ('dev','holdout')]
    for status in checks:
        require(status['proceed'],'STOP. No verdict. '+str(status))
        require((args.out/(status['split']+'-gate.json')).read_bytes()==canonical(status),'saved gate mismatch')
    verify_key(args.key,args.key_sha)
    keys=load_key(args.key,items)
    check=fixtures(args.spans,args.spans_sha)
    if args.spans_sha!='f6ebcb6586c00948421127cc16db8a0a596f97ed72d239f1217fd4cc615c6cde':
        raise ValueError('independent fixture commitment mismatch')
    qmap={q['item_id']:q for q in items}
    scored=[score_one(r,qmap[r['item_id']],t[r['transcript_id']],keys[r['item_id']]) for r in records]
    result=dict(gates=checks,independent_span_check=check,
                holdout=report(scored,'holdout'),development=report(scored,'dev'),
                inputs=dict(key=args.key_sha,raw=args.raw_sha,log=args.prefix_sha,
                            transcripts=args.transcripts_sha,items=args.items_sha,spans=args.spans_sha))
    args.results.mkdir(parents=True,exist_ok=False)
    write_new(args.results/'scores.jsonl',b''.join(canonical(r) for r in scored))
    write_new(args.results/'report.json',json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False).encode()+b'\n')
    for name in ['scores.jsonl','report.json']:
        print(sha(args.results/name),name)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    hold_args(p)
    for name in ('out','key','results','spans'):
        p.add_argument('--'+name,type=Path,required=True)
    for name in ('raw-sha','prefix-sha','key-sha','spans-sha'):
        p.add_argument('--'+name,required=True)
    analyze(p.parse_args())
