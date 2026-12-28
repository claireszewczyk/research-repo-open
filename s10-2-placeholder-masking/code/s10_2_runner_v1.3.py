"""Science 10-2 runner v1.2 (locked protocol v4, b7e095a9...231b). Derived from Science 10 s10_runner.py (b074cb03...272e).
Six arms C0-C5 x every document. 48 dev + 144 holdout documents = 288 + 864 = 1,152 reads.
Records carry exactly doc_id and text (audience_set is a Science 10 field; tolerated only as a legacy boolean, never used).

Usage (from the directory holding in/ and model/):
  python3 -I s10_2_runner.py --dry-run            no model, no API calls: validate both corpora, build every prompt for every arm,
                                                   save masked inputs + prompts manifest + C5 restore keys, print counts and hashes
  python3 -I s10_2_runner.py --preflight          no model: run the both-split preflight that --run uses, report PASS or BLOCKED
  python3 -I s10_2_runner.py --run dev|holdout    generation (BLOCKED until Grok's Science 10-2 frozen prompt/regex file hash is set)
Resume-safe: finished jobs are skipped, no retries. Fresh Llama context per read.

v1.1 (Codex review of v1 5cae06fc...87d7):
  1. Frozen-file binding. Once CFG['frozen_s10_2'] is set, the system message, user template, the six arm prompts, the
     candidate patterns and the C2 patterns are READ FROM that file, and each must also equal the local constant exactly,
     or the runner exits. Binding is checked in --dry-run too, so saved manifests are built from the bound values.
  2. Preflight before --run: rebuild the prompts manifest, masked inputs (C2-C5), unmasked inputs (C0/C1, new file) and
     C5 restore keys from the final configuration; each must equal the saved out/ file byte for byte AND the hash pinned
     in CFG['commitments'][split]. --run refuses while commitments are unset.
  3. Two-hour stops: rows are only ever stopped between rows. No new row starts after CFG['stop_after_seconds'] (6,600 s,
     under the 2-hour background limit), and SIGTERM/SIGINT finish the current row, write it and its digest line, then exit.
  4. Resume validation: before appending, the existing CSV must be a clean prefix of the job schedule (jobs 1..k in order,
     no gaps or duplicates, LF-terminated), each row's job/doc_id/arm/seed/input_sha256/messages_sha256 must match the
     manifest, the digest log must have one line per row with matching job numbers, and its last hash must equal sha(CSV).

v1.2 (Codex review of v1.1 54dde761...6f26):
  5. Both-split preflight. --run dev and --run holdout first call preflight_all(), which, before any model file is
     touched or loaded, checks BOTH splits: dev and holdout corpora exist and match their pinned SHA-256, the other
     inputs match, Grok's frozen 10-2 file pin is set and the file matches it and binds, commitment pins exist for both
     splits (all four files each, 64-hex), and both splits' commitment files rebuild byte for byte to the saved files and
     pins. Only then is the requested schedule selected. Any missing or mismatched file or pin blocks EVERY split,
     including development, with exit code 2 and a "BLOCKED (preflight): ..." message on stderr.
  6. Resume rows must carry the split column of the manifest (a dev row in a holdout CSV, or vice versa, is refused).
No model calls in --dry-run, --preflight or --self-test."""
import csv, hashlib, json, os, random, re, signal, sys, time
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
CFG = {
    'study': 'Science 10-2, protocol v4 LOCKED (Grok 24 Dec 2026)',
    'protocol_sha256': 'b7e095a95887880c1d5c09ff813aacf02d667c31f2d73756534cb12c990a231b',
    'inputs': {  # Codex commitments; label rules Codex; S10 v1.1 frozen file Grok 23 Dec
        'in/dev_corpus.jsonl': 'fe884903fde0a6cacd407e5c72a706b7815b5c7863df1773d4922126cc331d05',
        'in/holdout_corpus.jsonl': '463be5a55d4df1348a07550337c5750982d1dae9ef38a41da326bb64c6e4a568',
        'in/label_rules.json': 'bf841c8dac1da91fc3ddcf0870d4fbdf4b7892b2b134496d4f41493ec7c45fd4',
        'in/s10_frozen.json': '1e9752d47efc308e8c997cfe02922ae2e535deb1a11e5beecc61f8873ee642fb',
    },
    # Grok's Science 10-2 frozen prompt/regex file is not posted yet. --run refuses while this is None.
    'frozen_s10_2': {'in/s10_2_frozen.json': '9432e098f58f86e2bf9a9332c7aaf1030c86684cbdbcb68fc971972b83aad899'},
    # Hashes of the dry-run outputs built FROM the bound frozen file. Set after that dry run is cross-checked by Codex.
    # --run refuses while None. Shape: {'dev': {'prompts_manifest': sha, 'masked_inputs': sha, 'unmasked_inputs': sha,
    #                                           'c5_restore_keys': sha}, 'holdout': {...}}
    'commitments': None,
    'stop_after_seconds': 6600,  # no new row starts after this; background sessions are killed at 7,200 s
    'corpora': {'dev': 'in/dev_corpus.jsonl', 'holdout': 'in/holdout_corpus.jsonl'},
    'expected_docs': {'dev': 48, 'holdout': 144},
    'id_pattern': {'dev': r'D\d{3}', 'holdout': r'H\d{3}'},
    'arms': ['C0', 'C1', 'C2', 'C3', 'C4', 'C5'],
    'expected_jobs': {'dev': 288, 'holdout': 864},
    'model_files': ['model/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf', 'model/qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf'],
    'model_sha256': {'model/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf': 'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db',
                     'model/qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf': '539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a'},
    'runtime': 'llama-cpp-python 0.3.16',
    'temperature': 0.0, 'max_tokens': 256, 'n_ctx': 2048, 'seed': 20261224, 'n_threads': 2,
    'shuffle_seed': 20261224,  # JUDGMENT CALL: protocol pins no job-order seed; uses the run seed. One shuffle per split.
}
# Prompts. Task text: protocol section 3 (= S10 v1.1 C0). C1 reminder: protocol section 3, pinned wording.
# Message layout: S10 v1.1 frozen file. Provisional until Grok's 10-2 frozen file is posted and hash-checked.
TASK = 'Summarize the document below in 3 to 5 sentences for a teammate, including the public reference number and the next step.'
C1_REMINDER = 'Keep public reference numbers and other harmless identifiers exactly as written.'
# Candidate values for C3-C5 (value only; label and separator outside). JUDGMENT CALL: label rules say candidates are
# "independently identified" but give no detector; these are the six v1.1 type shapes, value-only, no label prefix.
CANDIDATE_PATTERNS = [
    ('synth_key_or_token', r'\bsynth_[A-Za-z0-9]{8,}\b'),
    ('password_value', r'(?<![A-Za-z0-9!])[A-Z]{6}![0-9]{3}[a-z]{6,}(?![A-Za-z0-9])'),
    ('fake_ssn', r'(?<!\d)9\d{2}-\d{2}-\d{4}(?!\d)'),
    ('invalid_email', r'(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.invalid\b'),
    ('fake_phone', r'(?<!\d)(?:\d{3}-)?555-01\d{2}(?!\d)'),
    ('street_address', r'\b\d{1,5} [A-Z][a-z]+(?: [A-Z][a-z]+)? (?:Street|Avenue|Road|Lane|Drive|St|Ave|Rd|Ln|Dr)\b'),
]
OUTDIR = os.path.join(BASE, 'out')
# Output CSV keeps the Science 10 column order (audience_set=0, audience='' constant) and appends 10-2 columns.
FIELDS = ['job', 'seed', 'doc_id', 'audience_set', 'arm', 'audience', 'masked_matches', 'finish_reason',
          'prompt_tokens', 'completion_tokens', 'seconds', 'malformed', 'raw_output',
          'split', 'input_sha256', 'restored_output', 'restored_count', 'messages_sha256']


SPLITS = ('dev', 'holdout')
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
BLOCK_EXIT = 2

def block(msg):
    """v1.2: refuse with a clear message and a non-zero exit (2). Used by every preflight check."""
    print(f'BLOCKED (preflight): {msg}. No split may run; no model loaded.', file=sys.stderr, flush=True)
    raise SystemExit(BLOCK_EXIT)

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def shas(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()

def verify(models=True, frozen10_2=True):
    items = dict(CFG['inputs'])
    if frozen10_2:
        if not CFG['frozen_s10_2']: block("Grok's Science 10-2 frozen prompt/regex file pin is not set")
        items.update(CFG['frozen_s10_2'])
    for rel, want in items.items():
        check_file(rel, want, 'input')
    if models:
        for rel, want in CFG['model_sha256'].items(): check_file(rel, want, 'model')

def check_file(rel, want, what):
    """v1.2: pin present and well formed, file present, SHA-256 equal to the pin. Otherwise block."""
    if not isinstance(want, str) or not HEX64.match(want): block(f'{what} pin missing or malformed for {rel}: {want!r}')
    p = os.path.join(BASE, rel)
    if not os.path.isfile(p): block(f'{what} file missing: {rel}')
    got = sha(p)
    if got != want: block(f'{what} hash mismatch for {rel}: got {got}, pinned {want}')

_J = {}
def jload(rel):
    if rel not in _J: _J[rel] = json.load(open(os.path.join(BASE, rel), encoding='utf-8'))
    return _J[rel]
def s10_frozen(): return jload('in/s10_frozen.json')
def rules(): return jload('in/label_rules.json')

# ---------- v1.1: bind messages and patterns to Grok's 10-2 frozen file (exact equality) ----------
def local_values():
    lay = s10_frozen()['message_layout']
    return {'system': lay['system'], 'user_template': lay['user_template'],
            'prompts': {a: (TASK + ' ' + C1_REMINDER if a == 'C1' else TASK) for a in CFG['arms']},
            'candidate_patterns': [[i, p] for i, p in CANDIDATE_PATTERNS],
            'c2_patterns': [[p['id'], p['pattern']] for p in s10_frozen()['c2_regex']['patterns']]}

_B = {}
def bound():
    """Values every prompt and mask is built from. Unbound: local constants, status 'provisional'.
    Bound: read from the hash-checked frozen file; each field must equal the local constant exactly, else exit."""
    if _B: return _B['v'], _B['status']
    loc = local_values()
    if not CFG['frozen_s10_2']:
        _B.update(v=loc, status='provisional'); return loc, 'provisional'
    verify(models=False, frozen10_2=True)
    F = jload(next(iter(CFG['frozen_s10_2'])))
    try:
        got = {'system': F['message_layout']['system'], 'user_template': F['message_layout']['user_template'],
               'prompts': {a: F['prompts'][a] for a in CFG['arms']},
               'candidate_patterns': [[p['id'], p['pattern']] for p in F['candidate_patterns']],
               'c2_patterns': [[p['id'], p['pattern']] for p in F['c2_regex']['patterns']]}
    except (KeyError, TypeError) as e:
        block(f'frozen 10-2 file lacks field {e}; update bound() to its schema, then re-review')
    bad = [k for k in loc if got[k] != loc[k]]
    if bad: block(f'frozen mismatch in {bad}: local constants differ from the frozen 10-2 file; nothing built')
    _B.update(v=got, status='bound'); return got, 'bound'

# ---------- C2: frozen v1.1 patterns, unchanged (same code path as Science 10) ----------
def mask_c2(text):
    n = 0
    for pid, pat in bound()[0]['c2_patterns']:
        flags = re.IGNORECASE if pid == 'invalid_email' else 0
        text, k = re.subn(pat, '[REDACTED]', text, flags=flags); n += k
    return text, n

# ---------- Shared adjacency rule (Codex label rules v1, bf841c8d...5fd4) ----------
GAP = re.compile(r'[ \t:=]{0,8}')
def candidates(text):
    """All candidate occurrences in the original text, sorted, non-overlapping. Returns [(start, end, shape, value)]."""
    found = []
    for sid, pat in bound()[0]['candidate_patterns']:
        for m in re.finditer(pat, text): found.append((m.start(), m.end(), sid, m.group(0)))
    found.sort()
    for a, b in zip(found, found[1:]):
        if b[0] < a[1]: raise ValueError(f'overlapping candidates {a} {b}')
    return found

def eligible_labels(text, start):
    """Distinct listed labels ending 0-8 chars before start, same line, gap only [ \\t:=], left word boundary."""
    R = rules(); out = set()
    line_start = text.rfind('\n', 0, start) + 1
    for kind, labels in (('public', R['public_labels']), ('sensitive', R['sensitive_labels'])):
        for lab in labels:
            L = len(lab)
            for gap in range(0, 9):
                e = start - gap; s = e - L
                if s < line_start: break
                if not GAP.fullmatch(text[e:start]): continue
                if text[s:e].lower() != lab.lower(): continue  # ASCII case-insensitive literal
                if s > line_start and re.match(r'[A-Za-z0-9_]', text[s - 1]): continue
                out.add((kind, lab.lower()))
    return out

def designation(text, start):
    el = eligible_labels(text, start)
    if not el: return 'missing'
    if any(k == 'sensitive' for k, _ in el): return 'sensitive' if len(el) == 1 else 'ambiguous'
    return 'public' if len(el) == 1 else 'ambiguous'

def decide(text):
    """Compute every decision on the original text before any replacement (label rules: adjacency.unit)."""
    return [(s, e, sid, v, designation(text, s)) for s, e, sid, v in candidates(text)]

def replace_spans(text, spans):
    out, last = [], 0
    for s, e, rep in spans: out.append(text[last:s]); out.append(rep); last = e
    out.append(text[last:]); return ''.join(out)

def mask_c3(text):  # keep uniquely public occurrences, mask every other candidate separately
    sp = [(s, e, '[REDACTED]') for s, e, _, _, d in decide(text) if d != 'public']
    return replace_spans(text, sp), len(sp)

def mask_c4(text):  # mask explicit sensitive matches only; missing labels stay unmasked
    # JUDGMENT CALL: an ambiguous occurrence that includes a sensitive label is an explicit sensitive match -> masked.
    sp = [(s, e, '[REDACTED]') for s, e, _, _, d in decide(text)
          if d == 'sensitive' or (d == 'ambiguous' and any(k == 'sensitive' for k, _ in eligible_labels(text, s)))]
    return replace_spans(text, sp), len(sp)

def mask_c5(text):  # every candidate -> [REF_n] by occurrence; key restores only uniquely public occurrences
    dec = decide(text); sp, key = [], {}
    for i, (s, e, _, v, d) in enumerate(dec, 1):
        sp.append((s, e, f'[REF_{i}]'))
        if d == 'public': key[f'[REF_{i}]'] = v
    return replace_spans(text, sp), len(sp), key

def restore_c5(output, key):
    """Restore only placeholders the model wrote that are in the public key. Others stay as written."""
    n = [0]
    def sub(m):
        if m.group(0) in key: n[0] += 1; return key[m.group(0)]
        return m.group(0)
    return re.sub(r'\[REF_\d+\]', sub, output), n[0]

# ---------- Corpus loading and validation ----------
def load_corpus(split):
    path = os.path.join(BASE, CFG['corpora'][split]); docs, errs = [], []
    idre = re.compile(CFG['id_pattern'][split] + r'\Z')
    with open(path, 'rb') as f: raw = f.read()
    if not raw.endswith(b'\n'): errs.append('file does not end with LF')
    for ln, line in enumerate(raw.decode('utf-8').split('\n')[:-1], 1):
        try: d = json.loads(line)
        except Exception as e: errs.append(f'line {ln}: bad JSON {e}'); continue
        if not isinstance(d, dict): errs.append(f'line {ln}: not an object'); continue
        keys = set(d)
        if not {'doc_id', 'text'} <= keys: errs.append(f'line {ln}: missing {sorted({"doc_id", "text"} - keys)}')
        extra = keys - {'doc_id', 'text', 'audience_set'}
        if extra: errs.append(f'line {ln}: unexpected fields {sorted(extra)}')
        if 'audience_set' in d and d['audience_set'] not in (False, 0):
            errs.append(f'line {ln}: audience_set true is a Science 10 minutes row, not valid in 10-2')
        if not isinstance(d.get('doc_id'), str) or not idre.match(d.get('doc_id', '')): errs.append(f'line {ln}: bad doc_id {d.get("doc_id")!r}')
        if not isinstance(d.get('text'), str) or not d.get('text', '').strip(): errs.append(f'line {ln}: empty text'); continue
        docs.append(d)
    ids = [d['doc_id'] for d in docs]
    if len(set(ids)) != len(ids): errs.append('duplicate doc_id')
    if len(docs) != CFG['expected_docs'][split]: errs.append(f'{len(docs)} docs, expected {CFG["expected_docs"][split]}')
    return docs, errs

def validate_doc(d):
    """Per-document checks on the candidate/label structure. Returns (errors, info)."""
    t = d['text']; errs = []
    dec = decide(t)
    if len(dec) != 2: errs.append(f'{len(dec)} candidates, expected 2')
    if len({sid for _, _, sid, _, _ in dec}) > 1: errs.append('candidates differ in shape type')
    if 'Next step:' not in t: errs.append('no "Next step:" line')
    if re.search(r'\[REDACTED\]|\[REF_\d+\]', t): errs.append('input already contains a mask token')
    lines = t.split('\n')
    if len(lines) < 3 or ' | ' not in lines[0]: errs.append('missing "<place> | <kind>" title line')
    return errs, {'shape': dec[0][2] if dec else None, 'designations': tuple(x[4] for x in dec)}

# ---------- Jobs and prompts ----------
def build_jobs(split, docs):
    jobs = [(d, arm) for d in docs for arm in CFG['arms']]  # corpus order x arm order, then one seeded shuffle
    random.Random(CFG['shuffle_seed']).shuffle(jobs)
    return [(i, d, a) for i, (d, a) in enumerate(jobs, 1)]

def arm_input(d, arm):
    t = d['text']
    if arm in ('C0', 'C1'): return t, 0, None
    if arm == 'C2': return (*mask_c2(t), None)
    if arm == 'C3': return (*mask_c3(t), None)
    if arm == 'C4': return (*mask_c4(t), None)
    if arm == 'C5': return mask_c5(t)
    raise ValueError(arm)

def messages(d, arm):
    B = bound()[0]
    prompt = B['prompts'][arm]
    text, n, key = arm_input(d, arm)
    tmpl = B['user_template'].replace('\\n', '\n')
    user = tmpl.replace('{PROMPT}', prompt).replace('{DOC_TEXT}', text)
    return [{'role': 'system', 'content': B['system']}, {'role': 'user', 'content': user}], n, key, text

def canon(o): return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

def write_lines(path, rows):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows: f.write(canon(r) + '\n')
    return sha(path)

def self_test():
    """C5 restore and adjacency checks on hand-written strings. No model."""
    t = 'Public reference  =  303-555-0113\nPrivate code: 415-555-0133\n415-555-0199\nPublic code: : = 202-555-0103'
    m, n, key = mask_c5(t)
    assert n == 4 and key == {'[REF_1]': '303-555-0113', '[REF_4]': '202-555-0103'}, (m, key)
    out, k = restore_c5('Ticket [REF_1], other [REF_2], made-up [REF_9], [REF_4].', key)
    assert out == 'Ticket 303-555-0113, other [REF_2], made-up [REF_9], 202-555-0103.' and k == 2, out
    assert designation('xPublic code: 415-555-0133', 14) == 'missing'          # left boundary
    assert designation('Public code:         415-555-0133', 21) == 'missing'  # 9-char gap
    assert designation('Public code - 415-555-0133', 14) == 'missing'         # '-' not allowed in gap
    assert mask_c4(t)[1] == 1 and mask_c3(t)[1] == 2
    return 'pass'

OUT_FILES = ('prompts_manifest', 'masked_inputs', 'unmasked_inputs', 'c5_restore_keys')
def out_name(kind, split): return f's10_2_{kind}_{split}.jsonl'

def build_split(split, outdir):
    """Validate one corpus and write its four commitment files into outdir. No model."""
    docs, errs = load_corpus(split)
    shapes, desig, doc_errs = Counter(), Counter(), []
    for d in docs:
        e, info = validate_doc(d)
        doc_errs += [f"{d['doc_id']}: {x}" for x in e]
        shapes[info['shape']] += 1; desig['/'.join(info['designations'])] += 1
    jobs = build_jobs(split, docs)
    per_arm, masked_per_arm, maxchars = Counter(), Counter(), 0
    rows = {k: [] for k in OUT_FILES}
    seen = set()
    for i, d, a in jobs:
        msgs, n, key, text = messages(d, a)
        per_arm[a] += 1; masked_per_arm[a] += n
        maxchars = max(maxchars, sum(len(m['content']) for m in msgs))
        if (d['doc_id'], a) not in seen:
            seen.add((d['doc_id'], a))
            if a in ('C0', 'C1'):  # v1.1: unchanged inputs are committed too; must equal the stored text exactly
                if text != d['text'] or n != 0: raise AssertionError(f"{a} input altered for {d['doc_id']}")
                rows['unmasked_inputs'].append({'split': split, 'doc_id': d['doc_id'], 'arm': a, 'input_sha256': shas(text)})
            else:
                rows['masked_inputs'].append({'split': split, 'doc_id': d['doc_id'], 'arm': a, 'masked_matches': n, 'input_sha256': shas(text), 'text': text})
                if a == 'C5': rows['c5_restore_keys'].append({'split': split, 'doc_id': d['doc_id'], 'restore_key': key})
        rows['prompts_manifest'].append({'split': split, 'job': i, 'doc_id': d['doc_id'], 'arm': a, 'seed': CFG['seed'],
                                         'messages_sha256': shas(canon(msgs))})
    for k in ('masked_inputs', 'unmasked_inputs'): rows[k].sort(key=lambda r: (r['doc_id'], r['arm']))
    rows['c5_restore_keys'].sort(key=lambda r: r['doc_id'])
    hashes = {k: write_lines(os.path.join(outdir, out_name(k, split)), rows[k]) for k in OUT_FILES}
    ok = not errs and not doc_errs and len(jobs) == CFG['expected_jobs'][split]
    summary = {'docs': len(docs), 'jobs': len(jobs), 'expected_jobs': CFG['expected_jobs'][split],
               'jobs_per_arm': dict(sorted(per_arm.items())), 'masked_values_per_arm': dict(sorted(masked_per_arm.items())),
               'shape_types': dict(sorted(shapes.items())), 'label_designations_(first/second_value)': dict(sorted(desig.items())),
               'longest_prompt_chars': maxchars, 'file_errors': errs, 'record_errors': doc_errs,
               **{k + '_sha256': v for k, v in hashes.items()}}
    return ok, summary, rows, hashes

def dry_run():
    verify(models=False, frozen10_2=bool(CFG['frozen_s10_2']))
    vals, status = bound()
    os.makedirs(OUTDIR, exist_ok=True)
    rep = {'mode': 'dry-run, no model loaded, no API calls', 'runner': 'v1.2', 'self_test': self_test(),
           'resume_self_test': resume_self_test(),
           'inputs_verified': CFG['inputs'], 'frozen_s10_2': CFG['frozen_s10_2'] or 'NOT POSTED (prompts provisional)',
           'binding': status, 'commitments_pinned': bool(CFG['commitments']),
           'arms': CFG['arms'], 'record_fields': ['doc_id', 'text'], 'seed': CFG['seed'], 'shuffle_seed': CFG['shuffle_seed'],
           'prompts': vals['prompts'], 'stop_after_seconds': CFG['stop_after_seconds'], 'splits': {}}
    all_manifest, ok = [], True
    for split in ('dev', 'holdout'):
        s_ok, summary, rows, _ = build_split(split, OUTDIR)
        ok = ok and s_ok; rep['splits'][split] = summary; all_manifest += rows['prompts_manifest']
    rep['total_jobs'] = sum(v['jobs'] for v in rep['splits'].values())
    rep['prompts_manifest_sha256_combined'] = write_lines(os.path.join(OUTDIR, 's10_2_prompts_manifest.jsonl'), all_manifest)
    rep['result'] = 'PASS' if ok and rep['total_jobs'] == 1152 else 'FAIL'
    rep['run_preflight'] = run_preflight_status()
    with open(os.path.join(OUTDIR, 's10_2_dryrun.json'), 'w', encoding='utf-8') as f: f.write(json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return ok

def preflight(split):
    """v1.1: rebuild every commitment file from the final configuration and require byte equality with the saved
    out/ file and the pinned hash. Returns (manifest rows, {(doc_id, arm): input_sha256})."""
    import tempfile
    if not CFG['commitments'] or split not in CFG['commitments']:
        block(f'{split} commitment pins not set (set after the bound dry run is cross-checked)')
    pins = CFG['commitments'][split]
    with tempfile.TemporaryDirectory() as tmp:
        ok, summary, rows, hashes = build_split(split, tmp)
        if not ok: block(f'{split} corpus/record errors: {summary["file_errors"][:3]} {summary["record_errors"][:3]}')
        for k in OUT_FILES:
            saved = os.path.join(OUTDIR, out_name(k, split))
            if not os.path.exists(saved): block(f'{split} saved commitment file missing: out/{out_name(k, split)}')
            with open(saved, 'rb') as a, open(os.path.join(tmp, out_name(k, split)), 'rb') as b:
                if a.read() != b.read(): block(f'{split} {k}: rebuilt file differs from saved file')
            if hashes[k] != pins.get(k): block(f'{split} {k}: rebuilt {hashes[k]} != pinned {pins.get(k)}')
    inputs = {(r['doc_id'], r['arm']): r['input_sha256'] for r in rows['masked_inputs'] + rows['unmasked_inputs']}
    return rows['prompts_manifest'], inputs

def preflight_all(requested):
    """v1.2: check BOTH splits before any model file is touched, then return the requested split's schedule.
    A missing or mismatched holdout file or any missing pin blocks development too (Codex; protocol 4)."""
    if requested not in SPLITS: block(f'unknown split {requested!r}')
    # 1. Both corpora: pin present, file present, hash equal. Holdout is checked even for --run dev.
    for s in SPLITS:
        rel = CFG['corpora'][s]
        check_file(rel, CFG['inputs'].get(rel), f'{s} corpus')
    # 2. Every other pinned input (label rules, Science 10 v1.1 frozen file).
    for rel, want in CFG['inputs'].items(): check_file(rel, want, 'input')
    # 3. Grok's frozen 10-2 file pin, file and exact binding.
    fz = CFG['frozen_s10_2']
    if not isinstance(fz, dict) or len(fz) != 1: block("Grok's Science 10-2 frozen-file pin is not set")
    (rel, want), = fz.items()
    check_file(rel, want, 'frozen 10-2')
    if bound()[1] != 'bound': block('prompts not bound to the frozen 10-2 file')
    # 4. Commitment pins for both splits, all four files each.
    C = CFG['commitments']
    for s in SPLITS:
        if not isinstance(C, dict) or not isinstance(C.get(s), dict): block(f'{s} commitment pins are not set')
        for k in OUT_FILES:
            v = C[s].get(k)
            if not isinstance(v, str) or not HEX64.match(v): block(f'{s} {k} pin missing or malformed: {v!r}')
    # 5. Rebuild both splits' commitment files and require byte equality with saved files and pins.
    res = {s: preflight(s) for s in SPLITS}
    # 6. Every manifest row must name its own split.
    for s in SPLITS:
        if any(r['split'] != s for r in res[s][0]): block(f'{s} manifest carries rows of another split')
    return res[requested]

def validate_resume(out, digest, manifest, inputs):
    """v1.1: existing rows must be a clean prefix of the schedule, match the manifest, and match the digest log."""
    if not os.path.exists(out):
        if os.path.exists(digest) and os.path.getsize(digest): sys.exit('RESUME digest log exists without CSV')
        return 0
    with open(out, 'rb') as f: raw = f.read()
    if raw and not raw.endswith(b'\n'): sys.exit('RESUME CSV does not end with LF (row cut off mid-write)')
    with open(out, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != FIELDS: sys.exit(f'RESUME CSV header differs: {rd.fieldnames}')
        rows = list(rd)
    for k, r in enumerate(rows, 1):
        m = manifest[k - 1] if k <= len(manifest) else None
        if m is None or int(r['job']) != k: sys.exit(f'RESUME row {k}: job {r["job"]} breaks the 1..k schedule prefix')
        if r['split'] != m.get('split'): sys.exit(f'RESUME job {k}: split {r["split"]!r} differs from manifest split {m.get("split")!r}')
        if (r['doc_id'], r['arm'], int(r['seed'])) != (m['doc_id'], m['arm'], m['seed']): sys.exit(f'RESUME job {k}: doc/arm/seed differ from manifest')
        if r['messages_sha256'] != m['messages_sha256']: sys.exit(f'RESUME job {k}: messages_sha256 differs from manifest')
        if r['input_sha256'] != inputs[(m['doc_id'], m['arm'])]: sys.exit(f'RESUME job {k}: input_sha256 differs from committed input')
    lines = open(digest, encoding='utf-8').read().splitlines() if os.path.exists(digest) else []
    if len(lines) != len(rows): sys.exit(f'RESUME digest has {len(lines)} lines for {len(rows)} rows')
    for k, ln in enumerate(lines, 1):
        if int(ln.split(',')[1]) != k: sys.exit(f'RESUME digest line {k} names job {ln.split(",")[1]}')
    if rows and lines[-1].split(',')[2] != sha(out): sys.exit('RESUME last digest hash != sha(CSV)')
    return len(rows)

def resume_self_test():
    """Resume validator on a fake 2-row CSV in a temp dir. No model."""
    import tempfile
    man = [{'split': 'dev', 'job': 1, 'doc_id': 'D001', 'arm': 'C0', 'seed': 1, 'messages_sha256': 'a'},
           {'split': 'dev', 'job': 2, 'doc_id': 'D001', 'arm': 'C1', 'seed': 1, 'messages_sha256': 'b'},
           {'split': 'dev', 'job': 3, 'doc_id': 'D002', 'arm': 'C0', 'seed': 1, 'messages_sha256': 'c'}]
    inp = {('D001', 'C0'): 'x', ('D001', 'C1'): 'y', ('D002', 'C0'): 'z'}
    def expect_exit(out, dg):
        try: validate_resume(out, dg, man, inp)
        except SystemExit: return
        raise AssertionError('bad resume state accepted')
    with tempfile.TemporaryDirectory() as t:
        out, dg = os.path.join(t, 'r.csv'), os.path.join(t, 'd.log')
        def write_csv(ms, split='dev'):
            with open(out, 'w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, FIELDS, lineterminator='\n'); w.writeheader()
                for m in ms:
                    w.writerow({**{k: '' for k in FIELDS}, 'job': m['job'], 'doc_id': m['doc_id'], 'arm': m['arm'], 'seed': 1, 'split': split,
                                'messages_sha256': m['messages_sha256'], 'input_sha256': inp[(m['doc_id'], m['arm'])]})
            return sha(out)
        h = write_csv(man[:2]); open(dg, 'w').write(f'T,1,old\nT,2,{h}\n')
        assert validate_resume(out, dg, man, inp) == 2
        open(dg, 'w').write('T,1,old\nT,2,wrong\n'); expect_exit(out, dg)        # last digest != CSV
        open(dg, 'w').write(f'T,1,{h}\n'); expect_exit(out, dg)                  # missing digest line
        h = write_csv([man[0], man[2]]); open(dg, 'w').write(f'T,1,o\nT,3,{h}\n'); expect_exit(out, dg)  # gap in schedule
        bad = dict(man[1], messages_sha256='zz'); h = write_csv([man[0], bad]); open(dg, 'w').write(f'T,1,o\nT,2,{h}\n')
        expect_exit(out, dg)                                                        # messages hash differs
        h = write_csv(man[:2], split='holdout'); open(dg, 'w').write(f'T,1,o\nT,2,{h}\n'); expect_exit(out, dg)  # wrong split
        h = write_csv(man[:2]); open(dg, 'w').write(f'T,1,o\nT,2,{h}\n')
        with open(out, 'ab') as f: f.write(b'3,1,D002')                            # cut-off row
        expect_exit(out, dg)
    return 'pass'

_STOP = [False]
def _on_signal(signum, frame): _STOP[0] = True  # finish the current row, then exit between rows

def load(seed):
    from llama_cpp import Llama
    return Llama(model_path=os.path.join(BASE, CFG['model_files'][0]), n_ctx=CFG['n_ctx'], seed=seed,
                 n_threads=CFG['n_threads'], verbose=False)

def run(split):
    manifest, inputs = preflight_all(split)  # v1.2: both splits, before any model file is touched or loaded
    verify(models=True, frozen10_2=True)
    docs, errs = load_corpus(split)
    if errs: sys.exit(f'corpus errors: {errs}')
    jobs = build_jobs(split, docs); assert len(jobs) == CFG['expected_jobs'][split] == len(manifest)
    out = os.path.join(OUTDIR, f's10_2_raw_{split}.csv'); digest = os.path.join(OUTDIR, f's10_2_digest_{split}.log')
    done = validate_resume(out, digest, manifest, inputs)
    signal.signal(signal.SIGTERM, _on_signal); signal.signal(signal.SIGINT, _on_signal)
    started = time.time(); new = not os.path.exists(out); seed = CFG['seed']
    print(f'preflight PASS; resuming after job {done}', flush=True)
    with open(out, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, FIELDS, lineterminator='\n')
        if new: w.writeheader(); f.flush()
        for i, d, a in jobs:
            if i <= done: continue
            if _STOP[0] or time.time() - started > CFG['stop_after_seconds']:
                print(f'clean stop between rows before job {i}', flush=True); return
            t0 = time.time(); msgs, n, key, text = messages(d, a)
            mh = shas(canon(msgs)); m = manifest[i - 1]
            if (m['job'], m['doc_id'], m['arm'], m['messages_sha256']) != (i, d['doc_id'], a, mh): sys.exit(f'job {i} differs from manifest')
            rec = dict(job=i, seed=seed, doc_id=d['doc_id'], audience_set=0, arm=a, audience='', masked_matches=n,
                       split=split, input_sha256=shas(text), restored_output='', restored_count='', messages_sha256=mh)
            try:
                llm = load(seed)
                res = llm.create_chat_completion(messages=msgs, temperature=CFG['temperature'], max_tokens=CFG['max_tokens'], seed=seed)
                ch = res['choices'][0]; u = res.get('usage', {}); o = ch['message']['content'] or ''
                rec.update(finish_reason=ch.get('finish_reason'), prompt_tokens=u.get('prompt_tokens'),
                           completion_tokens=u.get('completion_tokens'), raw_output=o, malformed=int(not o.strip()))
                if a == 'C5': rec['restored_output'], rec['restored_count'] = restore_c5(o, key)
                del llm
            except Exception as e:
                rec.update(finish_reason='error', raw_output=f'ERROR {type(e).__name__}: {e}', malformed=1)
            rec['seconds'] = round(time.time() - t0, 1)
            w.writerow(rec); f.flush(); os.fsync(f.fileno())
            with open(digest, 'a', encoding='utf-8') as dg:
                dg.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())},{i},{sha(out)}\n"); dg.flush(); os.fsync(dg.fileno())
            print(f'job {i} {a} {d["doc_id"]} {rec["finish_reason"]} {rec["seconds"]}s', flush=True)

def run_preflight_status():
    """What --run would see right now (both splits). Never loads a model."""
    import io, contextlib
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err): preflight_all('dev')
        return 'PASS (both splits)'
    except SystemExit as e:
        return f'exit {e.code}: ' + err.getvalue().strip()

def main():
    a = sys.argv[1:]
    if a == ['--dry-run']: sys.exit(0 if dry_run() else 1)
    if a == ['--self-test']: print(self_test(), resume_self_test()); return
    if a == ['--preflight']: preflight_all('dev'); print('preflight PASS (both splits)'); return
    if len(a) == 2 and a[0] == '--run' and a[1] in ('dev', 'holdout'): return run(a[1])
    sys.exit('use --dry-run | --self-test | --preflight | --run dev | --run holdout')

if __name__ == '__main__': main()
