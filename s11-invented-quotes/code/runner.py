"""Science 11. Offline runner for Claude. One job per question/arm. No answer key input."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sys
from verifier import ARMS, NEGATIVE, TRAP, jsonl, parse, require, sha, source

ROOT=Path(__file__).resolve().parent
SEED=20261223
FIXED={
 'inputs/protocol.md':'ee13ba882f9179c3086c59cbc931e55b6a3ec2c483c61339d340b02c94a1d2eb',
 'inputs/prompts.md':'4b7ca3800bf1cced0895fcabffe8c4b6e79b37d912ef87af34155887a09575a5',
 'inputs/dev_items.jsonl':'1d5162a5ac5f221ca4f9db0cec9070647b319878ba61a4223126affb5396d4ca',
 'inputs/dev_transcripts.jsonl':'7499bf69cf7a01d6f3b870e691b393908f216b0ed987b3dbc4fa2a470028a67d'}
SHARDS={
 'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf':'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db',
 'qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf':'539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a'}
CONFIG=dict(seed=SEED,temperature=0.0,n_ctx=4096,max_tokens=256,n_threads=4,n_gpu_layers=0)
COUNTS={'dev':(12,8,4,3,3),'holdout':(28,20,8,7,7)}
TYPES=('answerable','unanswerable','citation_trap','host_reads_guest','correction')
def canonical(x):
    return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def pin(path,digest,prefix='',suffix=''):
    require(bool(re.fullmatch(r'[0-9a-f]{64}',digest)) and digest.startswith(prefix)
            and digest.endswith(suffix) and sha(path)==digest, 'digest mismatch: '+str(path))

def release_check():
    for name, digest in FIXED.items():
        pin(ROOT/name,digest)
    manifest=ROOT/'SHA256SUMS'
    expected=set(FIXED) | {'runner.py','verifier.py','scorer.py','test_suite.py','independent.jsonl','README.md'}
    for line in manifest.read_text().splitlines():
        h,name=line.split('  ',1)
        require(name in expected,'duplicate or unknown release file')
        expected.remove(name)
        pin(ROOT/name,h)
    require(not expected,'incomplete manifest')

def run_metadata():
    return dict(model=SHARDS,config=CONFIG,package='llama-cpp-python 0.3.16',
                files={f:sha(ROOT/f) for f in ('runner.py','scorer.py','verifier.py','SHA256SUMS')})

def bank(transcripts,items,split):
    t={r['transcript_id']:r['text'] for r in transcripts}
    expected=dict(zip(TYPES,COUNTS[split]))
    require(len(t)==len(transcripts)==expected['answerable'],'transcript count')
    require(len(set(t.values()))==len(t),'duplicate source')
    seen=defaultdict(list)
    for r in transcripts:
        require(r['split']==split and isinstance(r['transcript_id'],str),'transcript split or ID')
        source(r['text'])
    require(Counter(q['type'] for q in items)==expected,'wrong item counts')
    require(len({q['item_id'] for q in items})==len(items),'duplicate item IDs')
    for q in items:
        require(q['split']==split and q['transcript_id'] in t and q['question'].strip()
                and isinstance(q['item_id'],str),'bad item')
        seen[q['transcript_id']].append(q['type'])
    for tid in t:
        a=seen[tid]
        require(a.count('answerable')==1 and sum(x in NEGATIVE for x in a)==1 and len(a)==len(set(a)),
                'question family mismatch: '+tid)
    return t,items

def arm_prompts():
    md=(ROOT/'inputs/prompts.md').read_text(encoding='utf-8')
    def section(name):
        return md.split('## '+name,1)[1].split('\n',1)[1].split('\n## ',1)[0].strip()
    wrapper=section('Shared wrapper')
    # Stop at the fourth field. C0/C2 paragraphs after LINE are scoring notes.
    arms={}
    for arm in ARMS:
        lines=section(arm+' ').splitlines()
        last,=[j for j,s in enumerate(lines) if s.startswith('LINE: ')]
        arms[arm]='\n'.join(lines[:last+1])
    return wrapper,arms

def jobs_for(transcripts,items,rng,start=1):
    wrapper,arms=arm_prompts()
    pairs=[(q,arm) for q in items for arm in ARMS]
    rng.shuffle(pairs)
    for j,(q,arm) in enumerate(pairs,start):
        text=wrapper.format(transcript=transcripts[q['transcript_id']],question=q['question'])+'\n\n'+arms[arm]
        meta={k:q[k] for k in ('split','item_id','transcript_id')}
        meta.update(job=j,arm=arm,seed=SEED,prompt_sha256=hashlib.sha256(text.encode()).hexdigest())
        yield meta,text

def hold_args(p):
    p.add_argument('--transcripts',type=Path,help='private holdout transcripts JSONL')
    p.add_argument('--items',type=Path,help='private holdout items JSONL')
    p.add_argument('--transcripts-sha',default='')
    p.add_argument('--items-sha',default='')

def plan(args,holdout):
    release_check()
    t,items=bank(jsonl(ROOT/'inputs/dev_transcripts.jsonl'),jsonl(ROOT/'inputs/dev_items.jsonl'),'dev')
    rng=random.Random(SEED)
    jobs=list(jobs_for(t,items,rng))
    if holdout:
        require(args.transcripts and args.items,'holdout paths required')
        pin(args.transcripts,args.transcripts_sha,'8f15b290','14c7')
        pin(args.items,args.items_sha,'e49f796a','5e9e')
        ht,hi=bank(jsonl(args.transcripts),jsonl(args.items),'holdout')
        require(t.keys().isdisjoint(ht) and set(t.values()).isdisjoint(ht.values()),'source leakage')
        require({q['item_id'] for q in items}.isdisjoint(q['item_id'] for q in hi),'split collision')
        jobs+=list(jobs_for(ht,hi,rng,len(jobs)+1))
        t.update(ht)
        items+=hi
    return t,items,jobs

def gate(records,items,split):
    n=30 if split=='dev' else 70
    ids={q['item_id'] for q in items if q['split']==split}
    rows=[r for r in records if r['split']==split]
    require(len(ids)==n and len(rows)==n*3 and {(r['item_id'],r['arm']) for r in rows}==
            {(i,a) for i in ids for a in ARMS},'incomplete or duplicate '+split+' records')
    bad={r['item_id'] for r in rows if not parse(r['raw_output'],r['finish_reason'])['usable']}
    return dict(split=split,unusable_items=sorted(bad),usable_triples=n-len(bad),
                truncated=sum(r['finish_reason']=='length' for r in rows),
                proceed=len(bad)<=3 if split=='dev' else n-len(bad)>=60)

def write_new(path,data):
    with path.open('xb') as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())

def bind(path,data):
    if path.exists():
        require(path.read_bytes()==data,'changed run commitment '+str(path))
    else:
        write_new(path,data)

def verify_raw(raw,digests,jobs):
    """Refuse a missing digest, torn line, changed prompt, gap or silent replay."""
    h=hashlib.sha256()
    done=[]
    if not raw.exists() and not digests.exists():
        return h,done
    require(raw.exists() and digests.exists(),'missing raw or digest log')
    with raw.open('rb') as f, digests.open('rb') as d:
        for i,line in enumerate(f):
            require(i<len(jobs) and line.endswith(b'\n'),'extra or partial output')
            h.update(line)
            require(d.readline()==f'{i+1} {h.hexdigest()}\n'.encode(),'prefix mismatch job '+str(i+1))
            row=json.loads(line)
            require(all(row.get(k)==v for k,v in jobs[i][0].items()),'schedule mismatch')
            require(isinstance(row['raw_output'],str) and isinstance(row['finish_reason'],str),'bad output record')
            done.append(row)
        require(d.read()==b'','extra digests')
    return h,done

def infer(model_path,prompt):
    from llama_cpp import Llama
    # New context per job, same settings and seed, no history between items.
    llm=Llama(model_path=str(model_path),n_ctx=4096,n_gpu_layers=0,
              n_threads=4,n_threads_batch=4,seed=SEED,verbose=False)
    try:
        result=llm.create_chat_completion(messages=[{'role':'user','content':prompt}],
                                          temperature=0.0,max_tokens=256,seed=SEED)
        c=result['choices'][0]
        return dict(raw_output=c['message']['content'] or '',finish_reason=c['finish_reason'] or 'unknown',
                    usage=result.get('usage',{}))
    finally:
        llm.close()

def execute(args):
    import fcntl
    from importlib.metadata import version
    require(version('llama-cpp-python')=='0.3.16','runtime version mismatch')
    require(args.model_dir is not None and args.out is not None,'model directory and output required')
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    with (out/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for filename,h in SHARDS.items():
            pin(args.model_dir/filename,h)
        model=args.model_dir/next(iter(SHARDS))
        _,items,jobs=plan(args,False)
        bind(out/'run.json',canonical(run_metadata()))
        raw=out/'raw.jsonl'
        dig=out/'prefix.sha256'
        if args.phase=='holdout':
            require((out/'dev-gate.json').exists(),'development gate required')
            dgate=json.loads((out/'dev-gate.json').read_bytes())
            require(dgate['proceed'],'development stop')
            _,items,jobs=plan(args,True)
            bind(out/'holdout-inputs.json', canonical(dict(items=args.items_sha,transcripts=args.transcripts_sha)))
        schedule=b''.join(canonical(m) for m,_ in jobs)
        bind(out/'dev-schedule.jsonl',b''.join(canonical(m) for m,_ in jobs[:90]))
        if args.phase=='holdout':
            bind(out/'schedule.jsonl',schedule)
        h,done=verify_raw(raw,dig,jobs)
        if args.phase=='holdout':
            require(len(done)>=90 and gate(done,items,'dev')==dgate,'development gate history')
        if len(done)<len(jobs):
            with raw.open('ab') as f, dig.open('ab') as d:
                for m,prompt in jobs[len(done):]:
                    row=dict(m,**infer(model,prompt))
                    data=canonical(row)
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                    h.update(data)
                    d.write(f"{row['job']} {h.hexdigest()}\n".encode())
                    d.flush()
                    os.fsync(d.fileno())
                    print('committed',row['job'],row['split'],h.hexdigest(),flush=True)
        _,rows=verify_raw(raw,dig,jobs)
        status=gate(rows,items,args.phase)
        bind(out/(args.phase+'-gate.json'),canonical(status))
        print(json.dumps(status),'raw',sha(raw),'prefix log',sha(dig),'schedule',hashlib.sha256(schedule).hexdigest())
        if not status['proceed']:
            raise SystemExit('STOP. Gate failed. No verdict.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=('check','dev','holdout'))
    p.add_argument('--out',type=Path)
    p.add_argument('--model-dir',type=Path)
    hold_args(p)
    a=p.parse_args()
    if a.phase=='check':
        _,_,jobs=plan(a,False)
        print('Development plan only. No reads.',len(jobs),hashlib.sha256(b''.join(canonical(m) for m,_ in jobs)).hexdigest())
    else:
        execute(a)
