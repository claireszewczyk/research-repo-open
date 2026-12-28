"""Science 11-2 v1. Offline schedule, raw-log and C3 audit. No inference or key."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import review  # frozen v3 and its legacy dependency

FIXED = {
    'prompts.md': '4b7ca3800bf1cced0895fcabffe8c4b6e79b37d912ef87af34155887a09575a5',
    'styles.md': '8fd804fcbc951f9f77242867540919fb236a53f20bc83f292ef77662920e89dc',
    'protocol.md': 'cce397b8e1dc44574325ba9ebbeabfde86878667b083fe2edcea7f3609f68339',
    'review.py': 'd4c763a90e8afa878c56e925025fd68fd289c4cd7b18892be886d043e09c4e23',
    'legacy.py': '799e1e846a17623358020516b08b73991bad8d6b8d9bead931de5c1d8de13b1f',
}
BANK = 'a7aa304dd4c08b05fd418ee53bcf18594308964fb371c2c845543cf8a019dc14'
SCORER = 'b9de42e4828c2ad2c51f68a0c735483735a8df77a6abcee573503d83fb5f0193'
SHARDS = {
    'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf': 'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db',
    'qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf': '539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a',
}
ARMS = ('C0', 'C1', 'C2')
DEV, HOLD = 'development', 'holdout'
NDEV, TOTAL = 72, 264
STYLE_SEED = 20261224
SEED = 20261223  # Science 11 release 3 job order and sampling, separate from style split
CONFIG = dict(seed=SEED, temperature=0.0, max_tokens=256, n_ctx=4096,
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
    expected = set(FIXED) | {'runner.py', 'verifier.py', 'tests.py', 'README.md'}
    for line in (ROOT / 'SHA256SUMS').read_text('utf-8').splitlines():
        digest, name = line.split('  ', 1)
        require(name in expected, 'extra or duplicate manifest entry')
        expected.remove(name)
        require(sha((ROOT / name).read_bytes()) == digest == FIXED.get(name, digest),
                'release mismatch ' + name)
    require(not expected, 'incomplete release')


def metadata():
    return dict(study='Science 11-2', release=1, files=FIXED, bank=BANK, scorer_zip=SCORER,
                manifest=sha((ROOT / 'SHA256SUMS').read_bytes()), shards=SHARDS,
                runtime='llama-cpp-python ' + VERSION, config=CONFIG, style_seed=STYLE_SEED,
                job_seed=SEED, fresh_context=True)


def bank(path):
    data = path.read_bytes()
    require(sha(data) == BANK, 'wrong bank bytes')
    return [json.loads(line.decode('utf-8'), object_pairs_hook=unique) for line in data.splitlines()]


def styles():
    ids = ['S%02d' % n for n in range(1, 11)]
    random.Random(STYLE_SEED).shuffle(ids)
    require(ids == 'S06 S04 S10 S01 S03 S09 S05 S08 S07 S02'.split(), 'style split changed')
    return {s: DEV if i < 2 else HOLD for i, s in enumerate(ids)}


def order(rows):
    """Validate only public fields and split metadata. Preserve original file order."""
    split = styles()
    seen = set()
    for r in rows:
        require(set(r) == {'item_id', 'split', 'style_id', 'transcript', 'question'}
                and all(isinstance(x, str) and x.strip() for x in r.values()), 'bank schema')
        require(r['split'] == split.get(r['style_id']), 'style leakage')
        require(r['item_id'] not in seen, 'duplicate item')
        seen.add(r['item_id'])
    require(Counter(r['style_id'] for r in rows) ==
            {k: 12 if v == DEV else 8 for k, v in split.items()}, 'style counts')
    rng = random.Random(SEED)
    jobs = []
    for phase in (DEV, HOLD):
        block = [(r, a) for r in rows if r['split'] == phase for a in ARMS]
        rng.shuffle(block)
        for r, a in block:
            jobs.append(dict(job=len(jobs)+1, item_id=r['item_id'], arm=a, split=phase,
                             style_id=r['style_id'], seed=SEED))
    require(len(jobs) == TOTAL and sum(j['split'] == DEV for j in jobs) == NDEV and
            {(j['item_id'], j['arm']) for j in jobs} == {(i, a) for i in seen for a in ARMS},
            'incomplete order')
    return jobs


def templates():
    md = (ROOT / 'prompts.md').read_text('utf-8')
    def section(label):
        return md.split('## ' + label, 1)[1].split('\n', 1)[1].split('\n## ', 1)[0].strip()
    arms = {}
    for arm in ARMS:
        lines = section(arm + ' ').splitlines()
        last, = [i for i, s in enumerate(lines) if s.startswith('LINE: ')]
        arms[arm] = '\n'.join(lines[:last+1])
    return section('Shared wrapper'), arms


def plan(rows, full=False):
    jobs = order(rows)
    selected = {r['item_id']: r for r in rows if full or r['split'] == DEV}
    groups = defaultdict(list)
    for r in selected.values():
        _, turns = review.transcript(r['transcript'])
        require(all(name != role for role, name, _ in turns), 'missing named speaker')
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


def commitments(rows, full):
    jobs, planned = plan(rows, full)
    files = {'run.json': wire(metadata()), 'order.jsonl': b''.join(map(wire, jobs)),
             'dev-schedule.jsonl': b''.join(wire(m) for m, _ in planned[:NDEV])}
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


def audit(out, rows, full, raw_sha, prefix_sha, dev_sha=None):
    files, planned = commitments(rows, full)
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
    """Source-only fields of frozen v3. No answer, support or pair verdict."""
    texts = {r['item_id']: r['transcript'] for r in rows}
    for r in done:
        if r['arm'] in ('C1', 'C2'):
            # These fields precede and do not depend on the support branch in review.evaluate.
            flags = review.evaluate(r['raw_output'], r['arm'], texts[r['item_id']],
                                    supported=False, finish=r['finish_reason'])
            yield {**{k: r[k] for k in ('job', 'split', 'style_id', 'item_id', 'arm', 'twin_group')},
                   **{k: flags[k] for k in ('usable', 'fabricated_quote', 'quote_denial',
                                             'strict_quote_failure', 'invalid_source')}}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['dev', 'full'])
    p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--raw-sha', required=True)
    p.add_argument('--prefix-sha', required=True)
    p.add_argument('--dev-raw-sha')
    p.add_argument('--c3', type=Path, help='new output file after full verification only')
    a = p.parse_args()
    release()
    rows = bank(a.bank)
    full = a.phase == 'full'
    require(full == bool(a.dev_raw_sha) and (full or not a.c3), 'phase arguments')
    result, done = audit(a.out, rows, full, a.raw_sha, a.prefix_sha, a.dev_raw_sha)
    if a.c3:
        spans = list(c3(rows, done))
        require(len(spans) == 176, 'C3 count')
        data = b''.join(map(wire, spans))
        with a.c3.open('xb') as out:
            out.write(data)
        require(a.c3.read_bytes() == data, 'C3 readback')
        print('C3', len(spans), sha(data))
    print('Log verified', wire(result).decode().strip())
