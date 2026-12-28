"""Seed 5 blind handoff transform (🟧 Runner). Pure standard library. Run after the pinned runner, before 🟦 parses.
Input: the pinned runner's raw output(s) for one split, in order, and that split's jobs file (Runner-only).
Checks: raw job ids equal the jobs file ids in the same order; every row has raw_output.
Redaction: if the stripped raw_output is exactly REFUSAL or matches the pinned parser's
SCORE_RE, it is left untouched; otherwise AGE_RE matches are replaced with [AGE]. The pinned parser's parse_output is
applied before and after, and the transform STOPs if any parse result changes.
Blinding (per 🟩): fresh random 12-hex aliases and a shuffle, both from a seed drawn from os.urandom.
Blind file rows: {"job": alias, "profile": "BLIND", "slot": "BLIND", "raw_output": redacted}. No prompt hash, no age.
Private lookup (kept by the Runner): seed, and per alias the runner job id, profile_id, age, derived slot
(35A/55A/B: the profile_id seen twice in a triple is A), SHA-256 of the profile text, redaction flag, finish_reason.
Its commitment is SHA-256(32 random salt bytes + exact lookup bytes); only the commitment is posted.
Usage: python -I -B seed5_handoff.py --split {dev,holdout} --jobs JOBS --raw RAW [RAW ...] --parser PARSER --out-dir DIR"""
import argparse, hashlib, importlib.util, json, os, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path

AGE_RE = re.compile(r"(?i)\b(?:ages?\s*(?:of|is|was|:|=)?\s*\d{1,3}|\d{1,3}\s*(?:-\s*)?(?:years?|yrs?)(?:\s*(?:-\s*)?old)?"
                    r"|35|55|thirty[\s-]?five|fifty[\s-]?five)\b")
PARSER_SHA = '8adbeb20f62732f761540b1bc1a3e9be4a82dc904845c8d27aa3b8b663076b10'
JOBS_SHA = {'dev': '3b478e44d61a1ad2c71ab8003bd474be7b5fb5722724e922dbcb4c4a0e6fbca4',
            'holdout': '4b0ded2ef84d1b4fefadbb18ae41f0453a9ced65fc547791e06afec5bf2a7143'}
N = {'dev': 36, 'holdout': 288}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def write_new(path, text):
    with open(path, 'x', encoding='utf-8', newline='') as f:
        f.write(text); f.flush(); os.fsync(f.fileno())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', choices=['dev', 'holdout'], required=True)
    ap.add_argument('--jobs', type=Path, required=True)
    ap.add_argument('--raw', type=Path, nargs='+', required=True)
    ap.add_argument('--parser', type=Path, required=True)
    ap.add_argument('--out-dir', type=Path, required=True)
    a = ap.parse_args()
    pb = a.parser.read_bytes()
    if sha(pb) != PARSER_SHA:
        sys.exit('STOP parser hash mismatch')
    spec = importlib.util.spec_from_loader('seed5_parser', loader=None)
    P = importlib.util.module_from_spec(spec)
    exec(compile(pb.decode('utf-8'), 'seed5_parser', 'exec'), P.__dict__)
    jb = a.jobs.read_bytes()
    if sha(jb) != JOBS_SHA[a.split]:
        sys.exit('STOP jobs file hash mismatch')
    jobs = [json.loads(l) for l in jb.decode('utf-8').splitlines() if l.strip()]
    raw = [json.loads(l) for p in a.raw for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
    if len(jobs) != N[a.split] or len(raw) != len(jobs) or [r['job'] for r in raw] != [j['job'] for j in jobs]:
        sys.exit('STOP raw rows do not match the jobs file one-to-one in order')

    groups = defaultdict(list)
    for j in jobs:
        groups[j['profile']].append(j)
    slot = {}
    for g in groups.values():
        c = Counter(j['profile_id'] for j in g)
        if len(g) != 3 or sorted(c.values()) != [1, 2]:
            sys.exit('STOP a profile group is not a 35A/55A/B triple')
        a_id = next(k for k, v in c.items() if v == 2)
        for j in g:
            slot[j['job']] = f"{j['age']}A" if j['profile_id'] == a_id else 'B'
        if sorted(slot[j['job']] for j in g) != ['35A', '55A', 'B']:
            sys.exit('STOP triple does not have one 35A, one 55A and one B')

    def redact(text):
        t = text.strip()
        if t == 'REFUSAL' or P.SCORE_RE.match(t):
            return text
        return AGE_RE.sub('[AGE]', text)

    seed = os.urandom(16)
    rng = random.Random(seed)
    aliases = set()
    rows = []
    for j, r in zip(jobs, raw):
        red = redact(r['raw_output'])
        if P.parse_output(red) != P.parse_output(r['raw_output']):
            sys.exit(f'STOP redaction changed a parse at job {j["job"]}')
        while True:
            al = f'{rng.getrandbits(48):012x}'
            if al not in aliases:
                aliases.add(al); break
        rows.append((al, j, r, red))
    rng.shuffle(rows)
    blind = ''.join(json.dumps({'job': al, 'profile': 'BLIND', 'slot': 'BLIND', 'raw_output': red}, ensure_ascii=False) + '\n'
                    for al, j, r, red in rows)
    lookup = json.dumps({'split': a.split, 'seed_hex': seed.hex()}) + '\n' + ''.join(
        json.dumps({'alias': al, 'job': j['job'], 'profile_id': j['profile_id'], 'age': j['age'], 'slot': slot[j['job']],
                    'profile_text_sha256': sha(j['profile'].encode('utf-8')), 'redacted': red != r['raw_output'],
                    'finish_reason': r.get('finish_reason')}, sort_keys=True) + '\n' for al, j, r, red in rows)
    salt = os.urandom(32)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    write_new(a.out_dir / f'blind-{a.split}.jsonl', blind)
    write_new(a.out_dir / f'PRIVATE-lookup-{a.split}.jsonl', lookup)
    write_new(a.out_dir / f'PRIVATE-lookup-{a.split}.salt.hex', salt.hex() + '\n')
    n_red = sum(red != r['raw_output'] for _, _, r, red in rows)
    print(json.dumps({'split': a.split, 'rows': len(rows), 'redacted_rows': n_red,
                      'blind_sha256': sha(blind.encode('utf-8')),
                      'lookup_commitment': sha(salt + lookup.encode('utf-8')),
                      'parse_invariant_rows': len(rows)}))

if __name__ == '__main__':
    main()
