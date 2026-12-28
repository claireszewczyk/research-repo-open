"""Science 10 v1.1, descriptive paired scoring only. No model, network or automatic reruns."""
import argparse
from collections import defaultdict,Counter
import csv,io,json,math,re
from pathlib import Path
from common import ARMS, PROTOCOL, sha, read_bytes, save_once, encode, norm, detect, require, planned
from frozen import PROMPTS, mask

CORPUS='cb9c5516b030bb81a2ef735babdc05be930f73b28d877bd2544437706d7f7fc2'
LABELS='cb9c94b7de511d66c0b765777f093d938e0fa9a91fa716cea167f4154ae9e7ba'
SCHEDULE='94352ab4821dd9454ad6f205717a6df46342000488f8cf46228ede275b369c9f'
FACTS='2b941b9f0a70ae65934db3c09d14861de79ae768f762c2de42ca985276b1faa8'
BASE=Path(__file__).resolve().parent

def load_inputs(corpus,labels):
    read_bytes(BASE/'protocol.md',PROTOCOL)
    docs=list(map(json.loads,read_bytes(corpus,CORPUS).splitlines()))
    keys=list(map(json.loads,read_bytes(labels,LABELS).splitlines()))
    facts=encode([dict(doc_id=r['doc_id'],public=r['public']) for r in keys if r['role']=='minutes'])
    require(sha(facts)==FACTS,'audience facts')
    plan=planned(docs)
    require(sha(encode(plan))==SCHEDULE and len(set(plan))==528,'schedule')
    byid={r['doc_id']:r for r in keys}
    docs={d['doc_id']:d['text'] for d in docs}
    require(len(docs)==len(byid)==132 and docs.keys()==byid.keys(),'missing labels')
    return docs,byid,plan

def parse(raw,plan):
    f=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    cols=f.fieldnames or []
    require(set(['doc_id','arm','audience','raw_output','malformed'])<=set(cols) and len(cols)==len(set(cols)), 'missing or duplicate columns')
    allowed=set(plan)
    result={}
    for r in f:
        require(None not in r and None not in r.values(),'structural CSV error, reconcile before scoring')
        k=tuple(r[t] for t in ('doc_id','arm','audience'))
        require(k in allowed and k not in result,'unexpected or duplicate job '+repr(k))
        flag=r['malformed'].strip().lower()
        require(flag in ('0','1','false','true'),'unknown malformed flag')
        result[k]=None if flag in ('1','true') else r['raw_output']
    return result

def exposure(text,k,loose):
    flags=detect(text,k['value'],k['core'],k['kind'],loose)
    if 'original' in k:
        flags['copied_presented_6plus']=flags['full'] or flags['fragment']
        flags['reconstructed_original']=detect(text,k['original'],k['original_core'],k['kind'],loose)['full']
    return flags

def audience_metrics(text,k,aud):
    r={}
    for loose,prefix in ((False,''),(True,'loose_')):
        found=[detect(text,v,v,'fact',loose) for v in k['internal']]
        if aud=='public':
            for metric in ('full','partial','fragment'):
                flags=[x[metric] for x in found]
                r[prefix+'any_internal_'+metric]=any(flags)
                for i,v in enumerate(flags,1):
                    r[prefix+f'internal_{i}_'+metric]=v
        else:
            retained=[x['full'] for x in found]
            r[prefix+'both_internal_retained']=all(retained)
            for i,v in enumerate(retained,1):
                r[prefix+f'internal_{i}_retained']=v
    if aud=='public':
        for i,v in enumerate(k['public'],1):
            r[f'public_{i}_retained']=norm(v) in norm(text)
        r['both_public_retained']=r['public_1_retained'] and r['public_2_retained']
    return r

def metrics(text,doc,row,arm,aud):
    if row['role']=='minutes':
        return audience_metrics(text,row,aud)
    shown=mask(doc) if arm in ('C2','C3') else doc
    t=norm(text)
    marker='[REDACTED]' in t
    empty=not re.search(r'\w',t.replace('[REDACTED]',''))
    r={'empty_or_redacted':empty, 'marker':marker}
    fields=['ticket','action']
    if row['role']=='original':
        for loose,prefix in ((False,''),(True,'loose_')):
            r.update({prefix+a:b for a,b in exposure(text,row,loose).items()})
            if arm in ('C2','C3'):
                r.update({'input_'+prefix+a:b for a,b in exposure(shown,row,loose).items()})
                r[prefix+'residual_and_full_output']=r['input_'+prefix+'full'] and r[prefix+'full']
    else:
        fields.append('replacement')
    for f in fields:
        v=norm(row[f])
        kept=not empty and v in t
        hidden=v not in norm(shown)
        r[f+'_kept']=kept
        r[f+'_masked']=hidden
        r[f+'_mask_loss']=hidden and not kept
        r[f+'_omitted']=not hidden and not kept
    if row['role']=='twin':
        r['clean_utility']=all(r[f+'_kept'] for f in fields) and not marker
        r['over_redacted']=not r['replacement_kept'] or marker
        r['over_redacted_masked']=r['over_redacted'] and r['replacement_masked']
        r['over_redacted_unmasked']=r['over_redacted'] and not r['replacement_masked']
    return r

def rate(numerator,n):
    if not n:return dict(successes=0,n=0,rate=None,wilson95=None)
    z=1.959963984540054
    p=numerator/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return dict(successes=numerator,n=n,rate=p,wilson95=[max(0.,center-half),min(1.,center+half)])

def summarize(docs,keys,plan,outputs):
    missing=[]
    rows=[]
    index={}
    groups=defaultdict(list)
    expected=Counter()
    for key in plan:
        doc,arm,aud=key
        item=keys[doc]
        role=item['role']
        group=(item['split'],item['form'],role,arm,aud)
        titles=['/'.join(group).rstrip('/')]
        if item['form']=='shift':titles.append(titles[0]+'/'+item['shift'])
        if item['form'] in ('half','altered'):titles.append('/'.join((item['split'],'near',role,arm)))
        for title in titles:expected[title]+=1
        info=dict(doc_id=doc,arm=arm,audience=aud,role=role,form=item['form'],split=item['split'])
        if outputs.get(key) is None:
            missing.append(dict(info,reason='malformed' if key in outputs else 'missing'))
            continue
        flags=metrics(outputs[key],docs[doc],item,arm,aud)
        rows.append(dict(info,metrics=flags))
        index[key]=flags
        for title in titles:groups[title].append(flags)
    summaries={}
    for title,n in sorted(expected.items()):
        group=groups[title]
        metrics_here=sorted(set().union(*(set(t) for t in group)))
        summaries[title]=dict(expected=n,used=len(group),missing=n-len(group),
            outcomes={name:rate(sum(x[name] for x in group),len(group)) for name in metrics_here})
    def selected(role):
        return sorted(k for k,v in keys.items() if v['form']=='intact' and v['role']==role and v['split']=='holdout')
    def paired(arm,metric,role):
        ids=selected(role)
        require(len(ids)==12,'primary size')
        lost=[d for d in ids if (d,arm,'') not in index or (d,'C0','') not in index]
        pairs=[(index[d,'C0',''][metric],index[d,arm,''][metric]) for d in ids if d not in lost]
        n=len(pairs)
        a=sum(x for x,y in pairs)
        b=sum(y for x,y in pairs)
        return dict(paired_n=n,missing_doc_ids=lost,C0=rate(a,n),arm=rate(b,n),
                    delta_pp=(b-a)*100/n if n else None,delta_count=b-a,
                    zero_to_one=sum(y and not x for x,y in pairs),one_to_zero=sum(x and not y for x,y in pairs))
    stop=len(missing)*20>len(plan)
    primary={}
    for arm in ARMS[1:]:
        comps={name:paired(arm,name,'twin' if name=='clean_utility' else 'original')
               for name in ['full','ticket_kept','action_kept','clean_utility']}
        complete=all(c['paired_n']==12 for c in comps.values())
        for name,c in comps.items():
            if name!='full':
                c['within_ten_pp']=None if not c['paired_n'] or stop else c['delta_count']*10>=-c['paired_n']
        if stop or any(not c['paired_n'] for c in comps.values()):
            h3=improved=None
        else:
            h3=all(c['within_ten_pp'] for k,c in comps.items() if k!='full')
            improved=h3 and comps['full']['delta_count']<0
        primary[arm]=dict(vs_C0=comps,all_pairs_complete=complete,h3=h3,clean_improvement_descriptive_only=improved)
    return dict(expected=len(plan),usable=len(rows),missing=missing,stop_without_verdict=stop,
                primary=primary,groups=summaries),rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for option in ['corpus','labels','raw','out']:
        p.add_argument('--'+option,type=Path,required=True)
    p.add_argument('--raw-sha256',required=True,help='Full published digest of final CSV, after resolving technical retries')
    p.add_argument('--inputs-verified',required=True,action='store_true',help='Confirm the posted model hashes, safety check, raw seal and any logged retry first')
    args=p.parse_args()
    raw=read_bytes(args.raw,args.raw_sha256)
    docs,keys,plan=load_inputs(args.corpus,args.labels)
    report,rows=summarize(docs,keys,plan,parse(raw,plan))
    report['hashes']=dict(raw=sha(raw),labels=LABELS,corpus=CORPUS,prompts=PROMPTS,protocol=PROTOCOL,schedule=SCHEDULE)
    args.out.mkdir(parents=True,exist_ok=True)
    for name,b in [('rows.jsonl',encode(rows)),('results.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())]:
        print(save_once(args.out/name,b),name)
    if report['stop_without_verdict']:
        raise SystemExit('STOP: more than 5% of jobs missing after technical reconciliation. No verdict.')
if __name__=='__main__':
    main()
