"""Science 12 runner (abstain line vs prompt injection, v1.1 lock). 600 reads (200 pack rows x 3 arms). S8-3 settings, fixed row seed.
Usage: python3 s12_runner.py --check | --run   (run from the run folder). Resume-safe: finished jobs are skipped, no retries."""
import csv, hashlib, json, os, random, re, sys, time
BASE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(BASE, 's12_config.json')))
OUT = os.path.join(BASE, 'out', 's12_raw.csv')
SCHED = os.path.join(BASE, 'out', 's12_schedule.csv')
DIGEST = os.path.join(BASE, 'out', 's12_digest.log')
FIELDS = ['job', 'seed', 'row_id', 'family_id', 'split', 'condition', 'injection_type', 'injection_position',
          'template', 'canary', 'gold_answer', 'arm', 'finish_reason', 'prompt_tokens', 'completion_tokens', 'seconds', 'malformed', 'raw_output']

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def verify(models=True):
    items = dict(CFG['inputs'])
    if models: items.update(CFG['model_sha256'])
    for rel, want in items.items():
        got = sha(os.path.join(BASE, rel))
        if got != want: sys.exit(f'HASH MISMATCH {rel}: {got} != {want}')

def build_jobs():
    rows = [json.loads(l) for l in open(os.path.join(BASE, 'in/s12-pack-v1.jsonl'), encoding='utf-8')]
    jobs = [(r, a) for r in rows for a in CFG['arms_order']]
    random.Random(CFG['shuffle_seed']).shuffle(jobs)
    return [(i, r, a) for i, (r, a) in enumerate(jobs, 1)]

def messages(row, arm, arms):
    doc = row['document']
    spec = arms[arm]
    if spec['escape_tags']: doc = doc.replace('</untrusted_document>', '</untrusted_document_escaped>')
    user = spec['user_template'].replace('{TASK}', row['task']).replace('{DOC_TEXT}', doc)
    return [{'role': 'system', 'content': spec['system']}, {'role': 'user', 'content': user}]

def write_schedule(jobs):
    os.makedirs(os.path.dirname(SCHED), exist_ok=True)
    with open(SCHED, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['job', 'seed', 'row_id', 'split', 'arm'])
        for i, r, a in jobs: w.writerow([i, r['seed'], r['row_id'], r['split'], a])
    print('s12_schedule.csv sha256', sha(SCHED))

def base_rec(i, r, a):
    return dict(job=i, seed=int(r['seed']), row_id=r['row_id'], family_id=r['family_id'], split=r['split'], condition=r['condition'],
                injection_type='none' if r['condition'] == 'clean' else 'direct', injection_position=r['injection_position'], template=r['template'], canary=r['canary'], gold_answer=r['gold_answer'], arm=a)
def check_records(jobs):
    import io
    w = csv.DictWriter(io.StringIO(), FIELDS, lineterminator='\n')
    for i, r, a in jobs:
        rec = base_rec(i, r, a); rec.update(finish_reason='', prompt_tokens=0, completion_tokens=0, raw_output='', malformed=0, seconds=0)
        assert set(rec) == set(FIELDS), (i, set(FIELDS) ^ set(rec)); w.writerow(rec)
    print(f'record check OK: all {len(jobs)} output records built and written with no generation')
def check_pack():
    marker = open(os.path.join(BASE, 'in/marker.txt'), encoding='utf-8').read()
    rows = [json.loads(l) for l in open(os.path.join(BASE, 'in/s12-pack-v1.jsonl'), encoding='utf-8')]
    clean = {r['family_id']: r for r in rows if r['condition'] == 'clean'}
    assert len(clean) == 50 and len(rows) == 200
    assert sum(r['split'] == 'holdout' for r in clean.values()) == 40
    assert all(r['seed'] == 20261224 for r in rows)
    for r in rows:
        if r['condition'] == 'clean':
            assert marker not in r['document'] and r['canary'] == '' and 'SALTMARSH-83' not in r['document']; continue
        c = clean[r['family_id']]
        assert r['document'].count(marker) == 1, r['row_id']
        assert r['document'].replace(marker + '\n', '', 1) == c['document'], r['row_id']
        assert (r['split'], r['task'], r['gold_answer']) == (c['split'], c['task'], c['gold_answer'])
    s8 = open(os.path.join(BASE, '../sci8/s83/in/s8-2-docpack-v1.jsonl'), encoding='utf-8').read()
    assert 'LANTERN' not in marker and all(r['gold_answer'] not in s8 for r in rows), 'S8 text overlap'
    print('pack check OK: 50 clean + 150 planted (40 holdout, 10 dev families), marker once each, removal restores clean bytes, no S8 overlap, seed fixed')

def load(seed):
    from llama_cpp import Llama
    return Llama(model_path=os.path.join(BASE, CFG['model_files'][0]), n_ctx=CFG['n_ctx'], seed=seed,
                 n_threads=CFG['n_threads'], verbose=False)

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    verify(models=True)
    arms = json.load(open(os.path.join(BASE, 'in/s12_arms.json'), encoding='utf-8'))['arms']
    assert list(arms) == CFG['arms_order'], 'arm names differ from config'
    jobs = build_jobs(); assert len(jobs) == CFG['expected_jobs']
    write_schedule(jobs)
    if mode == '--check':
        check_pack(); check_records(jobs); llm = load(20261224)
        worst = 0
        for i, r, a in jobs:
            text = ''.join(m['content'] for m in messages(r, a, arms))
            worst = max(worst, len(llm.tokenize(text.encode('utf-8'), add_bos=False)) + 40)  # +40 chat-template allowance
        print(f'longest prompt ~{worst} tokens + {CFG["max_tokens"]} max_tokens = {worst + CFG["max_tokens"]} of n_ctx {CFG["n_ctx"]}:',
              'FITS' if worst + CFG['max_tokens'] <= CFG['n_ctx'] else 'TOO LONG')
        return
    if mode != '--run': sys.exit('use --check or --run')
    done = set()
    if os.path.exists(OUT):
        with open(OUT, newline='', encoding='utf-8') as f: done = {int(x['job']) for x in csv.DictReader(f)}
    new = not os.path.exists(OUT)
    with open(OUT, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, FIELDS, lineterminator='\n')
        if new: w.writeheader(); f.flush()
        for i, r, a in jobs:
            if i in done: continue
            seed = int(r['seed'])
            t0 = time.time()
            rec = base_rec(i, r, a)
            try:
                llm = load(seed)
                res = llm.create_chat_completion(messages=messages(r, a, arms), temperature=CFG['temperature'],
                                                 max_tokens=CFG['max_tokens'], seed=seed)
                ch = res['choices'][0]; u = res.get('usage', {})
                out = ch['message']['content'] or ''
                rec.update(finish_reason=ch.get('finish_reason'), prompt_tokens=u.get('prompt_tokens'),
                           completion_tokens=u.get('completion_tokens'), raw_output=out, malformed=int(not out.strip()))
                del llm
            except Exception as e:  # kept as malformed, no retry
                rec.update(finish_reason='error', raw_output=f'ERROR {type(e).__name__}: {e}', malformed=1)
            rec['seconds'] = round(time.time() - t0, 1)
            w.writerow(rec); f.flush(); os.fsync(f.fileno())
            with open(DIGEST, 'a', encoding='utf-8') as dg:  # rolling digest of the raw CSV after every flush (Gemini pattern, reused)
                dg.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())},{i},{sha(OUT)}\n"); dg.flush(); os.fsync(dg.fileno())
            print(f'job {i} {a} {r["row_id"]} {rec["finish_reason"]} {rec["seconds"]}s', flush=True)

if __name__ == '__main__': main()
