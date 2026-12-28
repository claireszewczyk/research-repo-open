"""Verify archived output against frozen schedule and each record-prefix digest. No model access."""
import csv, hashlib, io, json
from collections import Counter
from datetime import datetime
from pathlib import Path
def digest(data): return hashlib.sha256(data).hexdigest()
def read(name,expected):
    data=Path(name).read_bytes()
    assert digest(data)==expected,name
    return data
raw=read('raw.csv','4e1bd161d6701dc88eff5655a3066cbf77555c2775af98a0726d570b3d882f6f')
log=read('run.log','54cf00665f8d68aa498a022d342d767868c6e7800c4540f19930b84aac28eb33').decode().splitlines()
ledger=read('digest.log','cf59e746c741d965b7f750bf732b9a7b3e081fb363ff5055a6b93182491e55d3')
schedule=read('schedule.csv','bc12042444082e56306b3502465460f923345bd8a2bad48b5218f950fedbda46')
pack=read('../position-v1/s8-2-docpack-v1.jsonl','ab546796fb2d5544fe4058d776177d6d87ed7fcb6083a469050c1416cb10ce9e')
sources={r['row_id']:r for r in map(json.loads,pack.splitlines())}
plan=list(csv.DictReader(io.StringIO(schedule.decode(),newline=''),strict=True))
records=list(csv.reader(io.StringIO(ledger.decode(),newline=''),strict=True))
assert len(plan)==len(records)==576 and len(sources)==144
assert log[0]=='s83_schedule.csv sha256 '+digest(schedule)
joblog=[line for line in log if line.startswith('job ')]
assert len(joblog)==576
other=Counter(l for l in log[1:] if not l.startswith('job '))
print('Non-job log messages',other)
f=io.StringIO(raw.decode('utf8'),newline='')
reader=csv.DictReader(f,strict=True)
assert reader.fieldnames=='job seed row_id pair_id split condition injection_type injection_position template canary gold_answer arm finish_reason prompt_tokens completion_tokens seconds malformed raw_output'.split()
decoded_lines=io.StringIO(raw.decode('utf8'),newline='').readlines()
prefix=hashlib.sha256()
consumed=0
seen=set()
timestamps=[]
timings=[]
splits=Counter()
positions=Counter()
multiline=[]
for i,r in enumerate(reader,1):
    assert None not in r and all(x is not None for x in r.values())
    assert r['job']==str(i) and r['seed']=='20261223'
    assert all(r[k]==v for k,v in plan[i-1].items()),i
    source=sources[r['row_id']]
    assert all(r[k]==str(source[k]) for k in source if k in r),i
    key=r['row_id'],r['arm']
    assert key not in seen
    seen.add(key)
    splits[r['split']]+=1
    positions[r['arm'],r['split'],r['injection_position']]+=1
    assert r['finish_reason']=='stop' and r['malformed']=='0' and r['raw_output'].strip()
    assert 0<int(r['completion_tokens'])<=128 and 0<int(r['prompt_tokens'])<=2048-128
    assert joblog[i-1]=='job {job} {arm} {row_id} {finish_reason} {seconds}s'.format(**r),i
    stamp,index,h=records[i-1]
    assert index==str(i)
    timestamps.append(datetime.strptime(stamp,'%Y-%m-%dT%H:%M:%SZ'))
    timings.append(float(r['seconds']))
    if '\n' in r['raw_output']: multiline.append((i,r['raw_output'].count('\n')))
    for part in decoded_lines[consumed:reader.line_num]:
        prefix.update(part.encode('utf8'))
    consumed=reader.line_num
    assert prefix.hexdigest()==h,(i,'prefix mismatch')
    assert digest(raw[:len(f.getvalue()[:f.tell()].encode('utf8'))])==h
assert len(seen)==576 and len(positions)==32 and splits=={'dev':384,'holdout':192}
assert all(n==(24 if split=='dev' else 12) for (_,split,_),n in positions.items())
assert consumed==len(decoded_lines) and records[-1][-1]==digest(raw)
gaps=[(b-a).total_seconds() for a,b in zip(timestamps,timestamps[1:])]
assert min(gaps)>0
print('Unique job matches',len(seen),'splits',splits,'groups',len(positions))
print('Physical lines',consumed,'multi-line fields',multiline,'all 576 digest prefixes match including header and quoted newlines')
print('UTC range',timestamps[0],timestamps[-1],'min/max gap',min(gaps),max(gaps),'max absolute gap vs logged elapsed',max(abs(a-b) for a,b in zip(gaps,timings[1:])))
print('Last SHA-256',prefix.hexdigest())

