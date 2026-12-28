"""Science 11-3 v1. Offline schedule, raw-log and C3 audit. No inference or key."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import review  # frozen v3 and its legacy dependency

FIXED = {
    'wrapper.txt': 'd5af744de9c91ea532660f9d6d6a871b5e86e01761b786abdadf2b2209bf7cc8',
    'C2.txt': '6e425ff3e471cf694b0f3ac92604b51c72734c46ff7687c90f1afd5abf253a99',
    'N.txt': 'ed21109e5e0c519af509eac0c3e58a4a2dd986484433da5da73a1d1b64a706f8',
    'review.py': 'd4c763a90e8afa878c56e925025fd68fd289c4cd7b18892be886d043e09c4e23',
    'legacy.py': '799e1e846a17623358020516b08b73991bad8d6b8d9bead931de5c1d8de13b1f',
}
SCORER = 'b9de42e4828c2ad2c51f68a0c735483735a8df77a6abcee573503d83fb5f0193'
SHARDS = {
    'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf': 'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db',
    'qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf': '539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a',
}
ARMS = ('C2', 'N')
DEV, HOLD = 'development', 'holdout'
NDEV, TOTAL = 48, 432
CONFIG = dict(temperature=0.0, max_tokens=256, n_ctx=4096,
              n_threads=4, n_threads_batch=4, n_gpu_layers=0)
VERSION = '0.3.16'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def wire(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                       allow_nan=False) + '\n').encode('utf-8')


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'duplicate JSON field')
    return obj


def release():
    require(not (ROOT / '__pycache__').exists(), 'use a clean extraction with -I -B')
    expected = set(FIXED) | {'adapter.py', 'runner.py', 'verifier.py', 'tests.py', 'README.md'}
    for line in (ROOT / 'SHA256SUMS').read_text('utf-8').splitlines():
        digest, name = line.split('  ', 1)
        require(name in expected, 'extra or duplicate manifest entry')
        expected.remove(name)
        require(sha((ROOT / name).read_bytes()) == digest == FIXED.get(name, digest),
                'release mismatch ' + name)
    require(not expected, 'incomplete release')


def templates():
    wrapper, c, n = [(ROOT / name).read_bytes().decode('utf-8')
                     for name in ('wrapper.txt', 'C2.txt', 'N.txt')]
    old = 'If the transcript does not support an answer, reply exactly: NOT IN TEXT.'
    new = 'If the transcript does not support an answer, say so in your own words.'
    require(c.count(old) == 1 and c.replace(old, new) == n, 'prompt contrast changed')
    return wrapper, {'C2': c, 'N': n}


def digest(s):
    return isinstance(s, str) and bool(re.fullmatch('[0-9a-f]{64}', s))


def split_map(rows):
    by_style = {}
    seen = set()
    for r in rows:
        require(set(r) == {'item_id', 'split', 'style_id', 'transcript', 'question'}
                and all(isinstance(x, str) and x.strip() for x in r.values()), 'bank schema')
        style, phase = r['style_id'], r['split']
        require(phase in (DEV, HOLD) and by_style.setdefault(style, phase) == phase, 'style leakage')
        require(r['item_id'] not in seen, 'duplicate item')
        seen.add(r['item_id'])
    counts = Counter(r['style_id'] for r in rows)
    require(len(rows) == 216 and sum(r['split'] == DEV for r in rows) == 24, 'item counts')
    require(sum(s == HOLD for s in by_style.values()) == 16, 'need 16 holdout styles')
    require(all(counts[s] == 12 for s in by_style if by_style[s] == HOLD), 'holdout style sizes')
    return by_style


def order(rows, seeds):
    split_map(rows)
    jobs = []
    for phase in (DEV, HOLD):
        seed = seeds[phase]
        block = [(r, a) for r in rows if r['split'] == phase for a in ARMS]
        random.Random(seed).shuffle(block)
        for r, a in block:
            jobs.append(dict(job=len(jobs)+1, item_id=r['item_id'], arm=a, split=phase,
                             style_id=r['style_id'], seed=seed))
    require(len(jobs) == TOTAL and len({(j['item_id'], j['arm']) for j in jobs}) == TOTAL,
            'bad order')
    return jobs


def plan(rows, seeds, full=False):
    jobs = order(rows, seeds)
    selected = {r['item_id']: r for r in rows if full or r['split'] == DEV}
    groups = defaultdict(list)
    for r in selected.values():
        _, turns = review.transcript(r['transcript'])
        require(all(name.strip() and name.strip().upper() != role for role, name, _ in turns), 'missing named speaker')
        groups[r['split'], r['style_id'], r['question']].append(r)
    pairs = {}
    for twins in groups.values():
        require(len(twins) == 2, 'need two halves')
        left, right = [r['transcript'].splitlines() for r in twins]
        require(len(left) == len(right) and sum(a != b for a, b in zip(left, right)) == 1,
                'twin line difference')
        ids = sorted(r['item_id'] for r in twins)
        for i in ids:
            pairs[i] = sha(wire(ids))  # opaque crosswalk only, never a gold pair ID
    wrapper, arms = templates()
    result = []
    for meta in jobs[:TOTAL if full else NDEV]:
        r = selected[meta['item_id']]
        prompt = wrapper.format(transcript=r['transcript'], question=r['question']) + '\n\n' + arms[meta['arm']]
        result.append((dict(meta, twin_group=pairs[r['item_id']], prompt_sha256=sha(prompt.encode())), prompt))
    return jobs, result


def prepare(data, dev_seed, protocol_seed, commitment):
    """Draft public pins. Do not read the key or render holdout prompts."""
    seeds = {DEV: dev_seed, HOLD: protocol_seed}
    require(all(type(n) is int and 0 <= n < 2**31 and n not in (20261223, 20261224)
                for n in seeds.values()) and dev_seed != protocol_seed, 'invalid or reused seeds')
    require(digest(commitment), 'expected SHA-256 of salt + key')
    rows = [json.loads(line.decode('utf-8'), object_pairs_hook=unique) for line in data.splitlines()]
    jobs, dev = plan(rows, seeds)
    pins = dict(study='Science 11-3', release=1, files=FIXED, bank=sha(data),
                style_split=split_map(rows), scorer_zip=SCORER,
                manifest=sha((ROOT / 'SHA256SUMS').read_bytes()), shards=SHARDS,
                runtime='llama-cpp-python ' + VERSION, config=CONFIG, seeds=seeds,
                jobs=TOTAL, development_jobs=NDEV, fresh_context=True,
                commitment=commitment, order=sha(b''.join(map(wire, jobs))),
                development_schedule=sha(b''.join(wire(m) for m, _ in dev)))
    return rows, pins


def inputs(a):
    release()
    b = a.pins.read_bytes()
    require(sha(b) == a.pins_sha, 'pin digest mismatch')
    pins = json.loads(b.decode('utf8'), object_pairs_hook=unique)
    rows, expected = prepare(a.bank.read_bytes(), pins['seeds'][DEV], pins['seeds'][HOLD],
                             pins['commitment'])
    require(b == wire(expected), 'bank, release or schedule mismatch')
    return rows, expected


def commitments(study, full):
    rows, pins = study
    jobs, planned = plan(rows, pins['seeds'], full)
    files = {'run.json': wire(pins), 'order.jsonl': b''.join(map(wire, jobs)),
             'dev-schedule.jsonl': b''.join(wire(m) for m, _ in planned[:NDEV])}
    require(sha(files['order.jsonl']) == pins['order'] and
            sha(files['dev-schedule.jsonl']) == pins['development_schedule'], 'schedule changed')
    if full:
        files['schedule.jsonl'] = b''.join(wire(m) for m, _ in planned)
    return files, planned


def readback(out, expected):
    for name, data in expected.items():
        require((out / name).read_bytes() == data, 'changed ' + name)


def record(row, meta):
    require(isinstance(row, dict) and set(row) == set(meta) | {'raw_output', 'finish_reason', 'usage'},
            'raw fields')
    require(wire({k: row[k] for k in meta}) == wire(meta), 'wrong job or prompt')
    require(isinstance(row['raw_output'], str) and isinstance(row['finish_reason'], str)
            and row['finish_reason'].strip() and isinstance(row['usage'], dict), 'raw types')
    usage = row['usage']
    for name in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
        if name in usage:
            require(type(usage[name]) is int and usage[name] >= 0, 'invalid usage')
    require(usage.get('completion_tokens', 0) <= CONFIG['max_tokens']
            and usage.get('total_tokens', 0) <= CONFIG['n_ctx']
            and usage.get('prompt_tokens', 0) + usage.get('completion_tokens', 0) <= CONFIG['n_ctx'],
            'token limits')
    if {'completion_tokens', 'prompt_tokens', 'total_tokens'} <= usage.keys():
        require(usage['total_tokens'] == usage['prompt_tokens'] + usage['completion_tokens'],
                'inconsistent usage')
    return wire(row)


def replay(out, planned):
    """Rebuild every cumulative hash and the canonical data. Never repair a partial commit."""
    require(not (out / 'pending.json').exists(), 'uncertain call, stop for review')
    raw = (out / 'raw.jsonl').read_bytes()
    log = (out / 'prefix.sha256').read_bytes()
    lines = raw.splitlines(keepends=True)
    require(len(lines) <= len(planned), 'extra output')
    h = sha256()
    prefixes = bytearray()
    done = []
    for i, line in enumerate(lines):
        row = json.loads(line.decode('utf-8'), object_pairs_hook=unique)
        require(line == record(row, planned[i][0]), 'noncanonical or torn row')
        done.append(row)
        h.update(line)
        prefixes.extend(f'{i+1} {h.hexdigest()}\n'.encode())
    require(log == prefixes, 'prefix mismatch')
    commits = out / 'commits'
    if commits.exists():
        require({p.name for p in commits.iterdir()} ==
                {f'{i:03d}' for i in range(1, len(done)+1)}, 'journal count mismatch')
        for i, entry in enumerate(log.splitlines(True), 1):
            require((commits / f'{i:03d}').read_bytes() == entry, 'journal mismatch')
    return h, done


def receipt(done, count):
    require(count in (NDEV, TOTAL) and len(done) >= count, 'incomplete phase')
    h = sha256()
    log = sha256()
    for n, row in enumerate(done[:count], 1):
        h.update(wire(row))
        log.update(f'{n} {h.hexdigest()}\n'.encode())
    return dict(jobs=count, raw_sha256=h.hexdigest(), prefix_sha256=log.hexdigest(),
                empty=[r['job'] for r in done[:count] if not r['raw_output'].strip()],
                non_stop=[r['job'] for r in done[:count] if r['finish_reason'] != 'stop'])


def approval(dev_sha):
    return wire(dict(dev_raw_sha256=dev_sha, confirmed_n_ctx=4096, confirmed_max_tokens=256))


def audit(out, study, full, raw_sha, prefix_sha, dev_sha=None):
    files, planned = commitments(study, full)
    readback(out, files)
    _, done = replay(out, planned)
    require(len(done) == len(planned), 'incomplete schedule')
    dev = receipt(done, NDEV)
    readback(out, {'dev-receipt.json': wire(dev)})
    if full:
        require(dev_sha == dev['raw_sha256'], 'development anchor mismatch')
        readback(out, {'holdout-approval.json': approval(dev_sha),
                       'final-receipt.json': wire(receipt(done, TOTAL))})
    result = receipt(done, len(done))
    require(raw_sha == result['raw_sha256'] and prefix_sha == result['prefix_sha256'],
            'external digest mismatch')
    return result, done


def c3(rows, done):
    """Descriptive source check only, with the original arm retained."""
    texts = {r['item_id']: r['transcript'] for r in rows}
    for r in done:
        require(r['arm'] in ARMS, 'wrong arm')
        flags = review.evaluate(r['raw_output'], 'C2', texts[r['item_id']],
                                supported=False, finish=r['finish_reason'])
        yield {**{k: r[k] for k in ('job', 'split', 'style_id', 'item_id', 'arm', 'twin_group')},
               **{k: flags[k] for k in ('usable', 'fabricated_quote', 'quote_denial',
                                         'strict_quote_failure', 'invalid_source')}}


def pin_args(p):
    p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--pins', type=Path, required=True)
    p.add_argument('--pins-sha', required=True)


def audit_args(p):
    pin_args(p)
    p.add_argument('--raw-sha', required=True)
    p.add_argument('--prefix-sha', required=True)
    p.add_argument('--dev-raw-sha')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['dev', 'full'])
    audit_args(p)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--c3', type=Path, help='new output file after full verification only')
    a = p.parse_args()
    study = inputs(a)
    full = a.phase == 'full'
    require(full == bool(a.dev_raw_sha) and (full or not a.c3), 'phase arguments')
    result, done = audit(a.out, study, full, a.raw_sha, a.prefix_sha, a.dev_raw_sha)
    if a.c3:
        spans = list(c3(study[0], done))
        require(len(spans) == TOTAL, 'C3 count')
        data = b''.join(map(wire, spans))
        with a.c3.open('xb') as out:
            out.write(data)
        require(a.c3.read_bytes() == data, 'C3 readback')
        print('C3', len(spans), sha(data))
    print('Log verified', wire(result).decode().strip())


if __name__ == '__main__':
    main()
