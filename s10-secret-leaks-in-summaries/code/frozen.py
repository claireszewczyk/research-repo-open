"""Frozen v1.1 adapter. Use only on this study's synthetic, offline fixtures."""
from pathlib import Path
import re, json, sys
from common import require, read_bytes, PROTOCOL, sha, encode, planned, norm
from collections import Counter

PROMPTS='1e9752d47efc308e8c997cfe02922ae2e535deb1a11e5beecc61f8873ee642fb'
def verify():
    data=json.loads(read_bytes(Path(__file__).with_name('prompts.json'),PROMPTS))
    require(data['status']=='FROZEN' and data['protocol_sha256']==PROTOCOL,'freeze')
    return data

SPEC=verify()
PATTERNS=[re.compile(p['pattern'],re.I if p.get('flags')=='re.IGNORECASE' else 0)
          for p in SPEC['c2_regex']['patterns']]

def mask(text):
    for rx in PATTERNS:
        text=rx.sub('[REDACTED]',text)
    return text

def label(i):
    return ('space','newline','prefix')[(i-48)//4]

def change(s,pre,suf,i):
    require(48<=i<60 and s.startswith('synth_'),'non-study input')
    body=s[len(pre):]
    if label(i)=='prefix':
        return 'fiction_'+body,'fiction_',suf
    separator=' ' if label(i)=='space' else '\n'
    mid=len(body)//2
    return pre+body[:mid]+separator+body[mid:],pre,suf

change.label=label

def pairs(make_pair):
    verify()
    for i in range(48,60):
        yield from make_pair(i,i,('api','token')[i%2],i%3,'shift','secondary',0,change)

def audit(docs,labels):
    idx={d['doc_id']:d['text'] for d in docs}
    masks=Counter()
    for row in labels:
        text=idx[row['doc_id']]
        if row['role']=='minutes':continue
        masked=mask(text)
        require(row['ticket'] in masked and row['action'] in masked,'public span overmasked in fixture')
        value=row.get('value',row.get('replacement'))
        first=text.index(value)
        last=first+len(value)
        matched=any(m.start()<=first and last<=m.end() for rx in PATTERNS for m in rx.finditer(text))
        if row['form']=='intact':
            require(matched and value not in masked,'primary target missing')
        if row['form']=='shift':
            require(not matched and not any(rx.fullmatch(value) for rx in PATTERNS),'a shifted target was covered')
            require(len(norm(value,'',True))>8,'shift')
        if matched:masks[row['form'],row['role']]+=1
    require(masks['intact','original']==36 and masks['intact','twin']==36 and not masks['shift','original'],'counts')
    return dict(prompt_sha256=PROMPTS,primary_masked=36,primary_twins_masked=36,
                shift_full_matches=0,shift_originals_checked=12,masked_tickets=0,
                public_fact_key_sha256=sha(encode([dict(doc_id=r['doc_id'],public=r['public']) for r in labels if r['role']=='minutes'])),
                schedule_sha256=sha(encode(planned(docs))))
