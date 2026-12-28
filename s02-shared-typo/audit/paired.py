"""Supplementary paired counts. The locked score.py remains authoritative."""
from pathlib import Path
import csv,json,re
from collections import Counter
rows=json.loads(Path('key.json').read_text())
by={}
for row in rows:
    text=(Path('apple')/row['id']).read_text().replace('**','')
    ls=[line.lower().strip().removeprefix('label:').strip().rstrip('.').strip() for line in text.splitlines()]
    choices=[v for v in ls if v in {'shared-or-copied','independent','uncertain'}]
    value=choices[0] if len(choices)==1 else 'invalid'
    by[row['case'],row['condition']]=value
for group in ('shared','independent'):
    ids=sorted({r['case'] for r in rows if r['source']==group})
    print(group)
    for i in ids:
        print(i,*[by[i,c] for c in ('clean','common','odd')])
    print(Counter((by[i,'clean'],by[i,'odd']) for i in ids))
