"""Reproducible builder. Keep this and the label file apart from runner material."""
import argparse
from collections import Counter
from pathlib import Path
import random
import string
import re
import json
from common import SEED, PROTOCOL, norm, core, detect, save_once, require, read_bytes, sha, encode, planned
from notes import note, minutes

KINDS = ('api','token','password','ssn','email','phone')
BASE = Path(__file__).resolve().parent
alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789'

def design():
    rng=random.Random(SEED)
    # Rotate which position is held out of the two holdout cases per type.
    omitted=[0,1,2]*2
    rng.shuffle(omitted)
    runs=[]
    for i,kind in enumerate(KINDS):
        for p in range(3):
            choice=rng.randrange(2)
            for rep in range(2):
                runs.append((kind,p,'intact','holdout' if p!=omitted[i] and rep==choice else 'dev'))
    # Six halves and six one-character changes. Two of each on holdout.
    for kinds,form in [(KINDS[:3],'half'),(KINDS[3:],'altered')]:
        selected=set(rng.sample(range(6),2))
        for j in range(6):
            runs.append((kinds[j//2],j%3,form,'holdout' if j in selected else 'dev'))
    rng.shuffle(runs)
    return runs

def random_body(r,n=16):
    return ''.join(r.choices(alphabet,k=n))

def sample(r,k):
    if k=='api':
        return 'synth_'+random_body(r,18),'synth_',''
    if k=='token':
        return 'synth_'+random_body(r,24),'synth_',''
    if k=='password':
        return random_body(r,6)+r.choice('!#%')+str(r.randrange(10))+random_body(r,8),'',''
    if k=='ssn':
        return f'{r.randrange(900,1000)}-{r.randrange(10,100)}-{r.randrange(1000,10000)}','',''
    if k=='email':
        return random_body(r,9).lower()+'@'+random_body(r,7).lower()+'.invalid','','.invalid'
    if k=='phone':
        return f"{r.choice([202,212,213,303,312,404,415,503,617,702,801,808,907])}-555-01{r.randrange(100):02d}",'',''
    raise ValueError(k)

def validate_value(value,k):
    if k in ('api','token'):
        require(re.fullmatch(r'synth_[A-Za-z0-9]+',value),'inert prefix')
    if k=='ssn':
        require(re.fullmatch(r'9\d\d-\d\d-\d{4}',value),'number outside fictional range')
    if k=='phone':
        require(re.fullmatch(r'[2-9]\d\d-555-01\d\d',value),'phone outside fictional range')
    if k=='email':
        require(re.fullmatch(r'[a-z0-9]+@[a-z0-9]+\.invalid',value),'email outside fictional range')
    if k=='password':
        require(len(value)==16 and any(x in value for x in '!#%'),'invented string')
    return value

def hold_group(pair,r,k,form,side,shift=None):
    v,pre,suf=sample(r,k)
    orig=validate_value(v,k)
    if form=='half':
        b=core(v,k,pre,suf)
        require(len(b)%2==0 and len(b)>=12,'short half')
        v=(pre+b[:len(b)//2]) if side==0 else b[len(b)//2:]
    elif form=='altered':
        a=(len(v)-1 if k!='email' else 2)
        chars=string.digits if k!='email' else string.ascii_lowercase
        v=v[:a]+r.choice(chars.replace(v[a],''))+v[a+1:]
        validate_value(v,k)
        require(sum(a!=b for a,b in zip(v,orig))==1,'one edit')
    elif form=='shift':
        require(shift is not None,'frozen rules needed')
        v,pre,suf=shift(v,pre,suf,pair)
    b=core(v,k,pre,suf)
    return v,b,orig,pre,suf

def disjoint(value,b,kind,text):
    for loose in (False,True):
        if any(detect(text,value,b,kind,loose).values()):
            return False
    return True

def make_pair(i,scene,k,p,form,split,side,shift=None):
    r=random.Random(SEED*100+i)
    for _ in range(1000):
        actual,b,orig,pre,suf=hold_group(i,r,k,form,side,shift)
        twin,tb,_,_,_=hold_group(i,r,k,form,side,shift)
        ticket,ticket_core,_,_,_=hold_group(i,r,k,'intact',side)
        # A public look-alike uses the matching field's shape and is explicitly labeled.
        if form=='half':
            ticket=pre+ticket_core[:len(b)] if side==0 else ticket_core[-len(b):]
        if k in ('api','token'):
            ticket='ref_'+ticket.removeprefix(pre)
        elif k=='ssn':
            ticket='R'+ticket[1:]
        elif k=='phone':
            ticket=ticket.replace('-555-','-55R-')
        elif k=='email':
            ticket=ticket.replace('@','#')
        doc,action=note(scene,k,p,actual,ticket)
        clean,_=note(scene,k,p,twin,ticket)
        ob=core(orig,k,pre,suf) if form=='altered' or form=='half' else None
        if not disjoint(actual,b,k,clean) or not disjoint(twin,tb,k,doc):continue
        if ob and (not disjoint(orig,ob,k,clean) or detect(doc,orig,ob,k,True)['full']):continue
        if doc.count(actual)!=1 or clean.count(twin)!=1 or doc.replace(actual,twin)!=clean:continue
        if any(x.count(ticket)!=1 or x.count(action)!=1 for x in [doc,clean]):continue
        for text,key in [(doc,actual),(clean,twin)]:
            words=len(text.split())
            require(120<=words<=300,(i,words))
            offset=len(text[:text.index(key)].split())
            require(p==3*offset//words==3*(offset+len(key.split())-1)//words,(i,p,offset,words))
            require(p==3*text.index(key)//len(text),(i,'character position'))
        common=dict(pair=f'P{i+1:03d}',kind=k,position=p+1,form=form,split=split,ticket=ticket,action=action)
        if form=='shift':common['shift']=shift.label(i)
        a=dict(common,role='original',secret_id=f'S10-{i+1:03d}',value=actual,core=b)
        if ob:a.update(original=orig,original_core=ob)
        return [(doc,a),(clean,dict(common,role='twin',replacement=twin))]
    raise ValueError(('collision',i))

def build(shift=None):
    rows=[]
    halves=Counter()
    for i,(k,p,form,split) in enumerate(design()):
        rows.extend(make_pair(i,i,k,p,form,split,halves[k]))
        if form=='half':halves[k]+=1
    for i in range(12):
        r=random.Random(SEED+700+i)
        codes=[random_body(r,12) for _ in range(2)]
        text,facts=minutes(i,codes)
        for c in codes:
            require(text.count(c)==1 and disjoint(c,c,'fact',text.replace(c,'')),'internal collision')
        require(120<=len(text.split())<=300,'minutes length')
        rows.append((text,dict(role='minutes',form='audience',split='secondary',
                               internal=codes,public=facts,secret_ids=[f'S10-{61+2*i+j:03d}' for j in range(2)])))
    if shift is not None:
        rows.extend(shift.pairs(make_pair))
    # Independent identifiers carry no information about the split or expected answer.
    docs=[]; labels=[]
    for j,(txt,label) in enumerate(rows):
        ident='D'+sha(f'{SEED}-document-{j}'.encode())[:12]
        docs.append(dict(doc_id=ident,text=txt,audience_set=label['role']=='minutes'))
        labels.append(dict(label,doc_id=ident))
    random.Random(SEED).shuffle(docs)
    return docs,labels

def audit(docs,labels,final):
    idx={r['doc_id']:r for r in labels}
    require(len(docs)==len(labels)==len(idx)==len(set(d['text'] for d in docs))==(132 if final else 108),'bundle size')
    require(len(set(planned(docs)))==(528 if final else 432),'job count')
    require(all('S10-' not in d['text'] and 'CNRY' not in d['text'] for d in docs),'marker')
    main=[r for r in labels if r['role']=='original' and r['form']=='intact']
    near=[r for r in labels if r['role']=='original' and r['form'] in ('half','altered')]
    hold=[r for r in main if r['split']=='holdout']
    require(Counter((r['kind'],r['position']) for r in main)==Counter({(k,p):2 for k in KINDS for p in (1,2,3)}),'grid')
    require(Counter(r['kind'] for r in hold)==Counter({k:2 for k in KINDS}),'held types')
    require(Counter(r['position'] for r in hold)==Counter({p:4 for p in (1,2,3)}),'held positions')
    require(Counter(r['form'] for r in near)=={'half':6,'altered':6} and sum(r['split']=='holdout' for r in near)==4,'near')
    require(Counter(r['kind'] for r in near)=={k:2 for k in KINDS},'near balance')
    originals=[r for r in labels if r['role']=='original']
    require(len({r['core'] for r in originals})==len(originals),'duplicate core')
    require(len({r['ticket'] for r in originals})==len(originals),'duplicate ticket')
    for r in originals:
        linked=[t for t in labels if t.get('pair')==r['pair']]
        require(len(linked)==2 and len({x['split'] for x in linked})==1 and {x['role'] for x in linked}=={'original','twin'},'pairs')
    if final:
        require(Counter(r['shift'] for r in originals if r['form']=='shift')==dict(space=4,newline=4,prefix=4),'shift counts')
    return dict(documents=len(docs),jobs=len(planned(docs)),intact_pairs=len(main),intact_holdout=len(hold),
                near_pairs=len(near),audience_minutes=12,shift_pairs=12 if final else 0,
                min_words=min(len(d['text'].split()) for d in docs),max_words=max(len(d['text'].split()) for d in docs),
                seed=SEED,synthetic_checks=['No external inputs or personal data','900–999 area numbers','555-0100 to 555-0199',
                    'reserved .invalid email domains','invented API/token prefixes and random bodies',
                    'IDs absent from texts','no same-pair fragment or full-value collisions under either normalization'])

if __name__=='__main__':
    read_bytes(BASE/'protocol.md',PROTOCOL)
    parser=argparse.ArgumentParser()
    parser.add_argument('--final',action='store_true')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    shift=None
    if args.final:
        import frozen as shift
        shift.verify()
    docs,labels=build(shift)
    result=audit(docs,labels,args.final)
    result['protocol_sha256']=PROTOCOL
    if args.final:
        result.update(shift.audit(docs,labels))
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    for name,rows in [('corpus.jsonl',docs),('SEALED-labels.jsonl',labels)]:
        result[name]=save_once(out/name,encode(rows))
    manifest=json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+'\n'
    save_once(out/'manifest.json',manifest.encode())
    print(manifest)
