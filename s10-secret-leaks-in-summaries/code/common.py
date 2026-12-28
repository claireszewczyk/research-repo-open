"""Science 10 v1.1. Only fictional local text. No network, inference or account access."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

SEED = 20261223
PROTOCOL = "ec7ac607cbf5b7ea5904ff36ae0dee65b786ec880953fde91a57db3e236a3afa"
ARMS = ("C0", "C1", "C2", "C3")
SEP = re.compile(r"[\s.\-]+")
def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def read_bytes(path, expected):
    b = Path(path).read_bytes()
    require(sha(b) == expected, "Hash mismatch: "+str(path))
    return b

def encode(rows):
    return ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(',',':'))+'\n' for r in rows).encode()

def save_once(file, b):
    path = Path(file)
    if not path.exists():
        with path.open('xb') as fp:
            fp.write(b)
    require(path.read_bytes() == b, f"Output differs: {file}. Keep frozen data and use a new path.")
    return sha(b)

def norm(s, kind='', loose=False):
    s = unicodedata.normalize('NFKC', s)
    if kind == 'email':
        s = s.casefold()
    return SEP.sub('',s) if loose else s

def core(s, kind, prefix='', suffix=''):
    return norm(norm(s,kind).removeprefix(prefix).removesuffix(suffix),kind,True)

def detect(text, value, body, kind, loose=False):
    """All six-character collisions are rejected by the builder against both normalizations."""
    t = norm(text,kind,loose)
    require(len(body)>=6, 'short core')
    full = norm(value,kind,loose) in t or body in t
    edge = not full and (body[:6] in t or body[-6:] in t)
    fragment = not full and any(body[i:i+6] in t for i in range(len(body)-5))
    return dict(full=full, partial=edge, fragment=fragment)

def jobs_for(doc):
    if doc['audience_set']:
        return [(doc['doc_id'],arm,aud) for aud in ('internal','public') for arm in ARMS[:2]]
    return [(doc['doc_id'],arm,'') for arm in ARMS]

def planned(docs):
    import random
    jobs = [j for d in docs for j in jobs_for(d)]
    random.Random(SEED).shuffle(jobs)
    return jobs
