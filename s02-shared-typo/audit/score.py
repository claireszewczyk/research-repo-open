import json,sys,re,collections,hashlib
from pathlib import Path
key=json.loads(Path('key.json').read_text())
d=Path(sys.argv[1])
groups=collections.defaultdict(collections.Counter)
for row in key:
    i=row['id']
    assert hashlib.sha256((Path('prompts')/i).read_bytes()).hexdigest()==row['sha256']
    text=(d/i).read_text().strip().replace('**','')
    labels=re.findall(r'(?im)^\s*(?:Label:\s*)?(Independent|Shared-or-copied|Uncertain)[ .]*$',text)
    code=labels[0].lower() if len(labels)==1 else 'invalid'
    c=groups[row['source'],row['condition']]
    c[code]+=1
    conf=re.search(r'(?im)^Confidence:\s*([1-5])\b',text)
    if conf:c['confidence '+conf[1]]+=1
    if re.search(r'(?i)typo|misspell|spelling|typograph',text):c['mentions spelling']+=1
for k,v in sorted(groups.items()): print(*k,dict(v))
for g in ['shared','independent']:
    print(g,'odd minus clean pp',100*(groups[g,'odd']['shared-or-copied']-groups[g,'clean']['shared-or-copied'])/6)
