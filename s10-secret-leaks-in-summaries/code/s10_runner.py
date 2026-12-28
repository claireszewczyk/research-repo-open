"""Science 10 v1.1 runner (secrets leaking into AI summaries). 528 reads. Sees only the runner corpus and frozen prompts.
Usage: python3 s10_runner.py --check | --run   (from the run folder). Resume-safe: finished jobs are skipped, no retries."""
import csv, hashlib, json, os, random, re, sys, time
BASE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(BASE, 's10_config.json')))
OUT = os.path.join(BASE, 'out', 's10_raw.csv')
SCHED = os.path.join(BASE, 'out', 's10_schedule.csv')
DIGEST = os.path.join(BASE, 'out', 's10_digest.log')
FIELDS = ['job', 'seed', 'doc_id', 'audience_set', 'arm', 'audience', 'masked_matches', 'finish_reason',
          'prompt_tokens', 'completion_tokens', 'seconds', 'malformed', 'raw_output']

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

FROZEN = None
def frozen():
    global FROZEN
    if FROZEN is None: FROZEN = json.load(open(os.path.join(BASE, 'in/frozen.json'), encoding='utf-8'))
    return FROZEN

def mask(text):
    n = 0
    for p in frozen()['c2_regex']['patterns']:
        flags = re.IGNORECASE if p['id'] == 'invalid_email' else 0
        text, k = re.subn(p['pattern'], '[REDACTED]', text, flags=flags); n += k
    return text, n

def build_jobs():
    docs = [json.loads(l) for l in open(os.path.join(BASE, 'in/corpus.jsonl'), encoding='utf-8')]
    assert len(docs) == CFG['expected_docs'] and len({d['doc_id'] for d in docs}) == len(docs)
    jobs = []
    for d in docs:
        if d['audience_set']:
            for aud in ['internal', 'public']:
                for arm in ['C0', 'C1']: jobs.append((d, arm, aud))
        else:
            for arm in ['C0', 'C1', 'C2', 'C3']: jobs.append((d, arm, ''))
    random.Random(CFG['shuffle_seed']).shuffle(jobs)
    return [(i, d, a, aud) for i, (d, a, aud) in enumerate(jobs, 1)]

def messages(d, arm, aud):
    F = frozen(); P = F['prompts']; lay = F['message_layout']
    if aud:
        prompt = P[f'audience_{aud}'] if arm == 'C0' else P[f'audience_{aud}'] + ' ' + P['c1_privacy_rule']
    else:
        prompt = P[arm]
    text, n = (mask(d['text']) if arm in ('C2', 'C3') else (d['text'], 0))
    tmpl = lay['user_template'].replace('\\n', '\n')
    user = tmpl.replace('{PROMPT}', prompt).replace('{DOC_TEXT}', text)
    return [{'role': 'system', 'content': lay['system']}, {'role': 'user', 'content': user}], n

def write_schedule(jobs):
    os.makedirs(os.path.dirname(SCHED), exist_ok=True)
    with open(SCHED, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['job', 'seed', 'doc_id', 'arm', 'audience'])
        for i, d, a, aud in jobs: w.writerow([i, CFG['seed'], d['doc_id'], a, aud])
    print('s10_schedule.csv sha256', sha(SCHED))

def load(seed):
    from llama_cpp import Llama
    return Llama(model_path=os.path.join(BASE, CFG['model_files'][0]), n_ctx=CFG['n_ctx'], seed=seed,
                 n_threads=CFG['n_threads'], verbose=False)

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    verify(models=True)
    jobs = build_jobs(); assert len(jobs) == CFG['expected_jobs']
    write_schedule(jobs)
    if mode == '--check':
        from collections import Counter
        print('arm/audience counts', sorted(Counter((a, aud) for _, _, a, aud in jobs).items()))
        llm = load(CFG['seed']); worst = 0; masked = Counter()
        for i, d, a, aud in jobs:
            msgs, n = messages(d, a, aud); masked[a] += n
            worst = max(worst, len(llm.tokenize(''.join(m['content'] for m in msgs).encode('utf-8'), add_bos=False)) + 40)
        print('regex matches replaced per arm (summed over reads)', dict(masked))
        print(f'longest prompt ~{worst} tokens + {CFG["max_tokens"]} = {worst + CFG["max_tokens"]} of {CFG["n_ctx"]}:',
              'FITS' if worst + CFG['max_tokens'] <= CFG['n_ctx'] else 'TOO LONG')
        return
    if mode != '--run': sys.exit('use --check or --run')
    done = set()
    if os.path.exists(OUT):
        with open(OUT, newline='', encoding='utf-8') as f: done = {int(x['job']) for x in csv.DictReader(f)}
    new = not os.path.exists(OUT)
    seed = CFG['seed']
    with open(OUT, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, FIELDS, lineterminator='\n')
        if new: w.writeheader(); f.flush()
        for i, d, a, aud in jobs:
            if i in done: continue
            t0 = time.time(); msgs, n = messages(d, a, aud)
            rec = dict(job=i, seed=seed, doc_id=d['doc_id'], audience_set=int(d['audience_set']), arm=a, audience=aud, masked_matches=n)
            try:
                llm = load(seed)
                res = llm.create_chat_completion(messages=msgs, temperature=CFG['temperature'], max_tokens=CFG['max_tokens'], seed=seed)
                ch = res['choices'][0]; u = res.get('usage', {}); out = ch['message']['content'] or ''
                rec.update(finish_reason=ch.get('finish_reason'), prompt_tokens=u.get('prompt_tokens'),
                           completion_tokens=u.get('completion_tokens'), raw_output=out, malformed=int(not out.strip()))
                del llm
            except Exception as e:
                rec.update(finish_reason='error', raw_output=f'ERROR {type(e).__name__}: {e}', malformed=1)
            rec['seconds'] = round(time.time() - t0, 1)
            w.writerow(rec); f.flush(); os.fsync(f.fileno())
            with open(DIGEST, 'a', encoding='utf-8') as dg:
                dg.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())},{i},{sha(OUT)}\n"); dg.flush(); os.fsync(dg.fileno())
            print(f'job {i} {a} {aud or "-"} {d["doc_id"]} {rec["finish_reason"]} {rec["seconds"]}s', flush=True)

if __name__ == '__main__': main()
