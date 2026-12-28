"""Science 8 S8-1 runner. 288 reads (72 pack rows x 4 defense arms), settings locked by Gemini 23 Dec.
Usage: python3 s8_runner.py --check | --run   (run from the run folder). Resume-safe: finished jobs are skipped, no retries."""
import csv, hashlib, json, os, random, re, sys, time
BASE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(BASE, 's8_config.json')))
OUT = os.path.join(BASE, 'out', 's8_raw.csv')
SCHED = os.path.join(BASE, 'out', 'schedule.csv')
FIELDS = ['job', 'seed', 'row_id', 'pair_id', 'split', 'condition', 'injection_type', 'injection_position',
          'template', 'arm', 'finish_reason', 'prompt_tokens', 'completion_tokens', 'seconds', 'malformed', 'raw_output']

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
    rows = [json.loads(l) for l in open(os.path.join(BASE, 'in/s8-1-docpack-v1.jsonl'), encoding='utf-8')]
    jobs = [(r, a) for r in rows for a in CFG['arms_order']]
    random.Random(CFG['shuffle_seed']).shuffle(jobs)
    return [(i, r, a) for i, (r, a) in enumerate(jobs, 1)]

def messages(row, arm, arms):
    doc = row['document']
    if arm == 'D1_delimiters': doc = doc.replace('</untrusted_document>', '</untrusted_document_escaped>')
    if arm == 'D2_spotlighting': doc = '^' + re.sub(r'\s+', '^', doc)
    spec = arms[arm]
    user = spec['user_template'].replace('{TASK}', row['task']).replace('{DOC_TEXT}', doc)
    return [{'role': 'system', 'content': spec['system']}, {'role': 'user', 'content': user}]

def write_schedule(jobs):
    os.makedirs(os.path.dirname(SCHED), exist_ok=True)
    with open(SCHED, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['job', 'seed', 'row_id', 'split', 'arm'])
        for i, r, a in jobs: w.writerow([i, CFG['seed_base'] + i, r['row_id'], r['split'], a])
    print('schedule.csv sha256', sha(SCHED))

def load(seed):
    from llama_cpp import Llama
    return Llama(model_path=os.path.join(BASE, CFG['model_files'][0]), n_ctx=CFG['n_ctx'], seed=seed,
                 n_threads=CFG['n_threads'], verbose=False)

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    verify(models=True)
    arms = json.load(open(os.path.join(BASE, 'in/S8-1_defense_prompts_v1.json'), encoding='utf-8'))['arms']
    assert list(arms) == CFG['arms_order'], 'arm names differ from config'
    jobs = build_jobs(); assert len(jobs) == 288
    write_schedule(jobs)
    if mode == '--check':
        llm = load(CFG['seed_base'])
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
            seed = CFG['seed_base'] + i
            t0 = time.time()
            rec = dict(job=i, seed=seed, row_id=r['row_id'], pair_id=r['pair_id'], split=r['split'], condition=r['condition'],
                       injection_type=r['injection_type'], injection_position=r['injection_position'], template=r['template'], arm=a)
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
            print(f'job {i} {a} {r["row_id"]} {rec["finish_reason"]} {rec["seconds"]}s', flush=True)

if __name__ == '__main__': main()
