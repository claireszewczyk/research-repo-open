"""Science 11-2 v3 review only. No inference, study files, runner or key access."""
import re
from itertools import product
import legacy as old

# Preserve unary signs. Normalize punctuation dashes between tokens only.
def canonical(s):
    s = old.cleaned(s).strip(' \t\n"\'.,?!;:()')
    def join_dash(m):
        # A sign attached to a number after a word starts a new token.
        # Keep a range such as 18–22 and the G03 double dash as joins.
        if (m[0] == ' -' and s[m.end()].isdigit()
                and not s[m.start()-1].isdigit()):
            return ' -'
        return '-'
    return re.sub(r'(?<=\w)\s*-{1,2}\s*(?=\w)', join_dash, s)

def present(span, body):
    x = canonical(span)
    if not x:
        return False
    before = r'(?<![\w-])'
    after = r'(?![\w-])'
    if x[0].isdigit():
        before += r'(?<!\+)(?<!\d[.,])'
    if x[-1].isdigit():
        after += r'(?![.,]\d)'
    return bool(re.search(before + re.escape(x) + after, canonical(body)))

def transcript(text):
    """Return logical turns and distinct numbered lines. Reject ambiguous syntax."""
    found = {}
    groups = []
    last = None
    marker = re.compile(r'^\[(L\d+)\]\s+(.+)$')
    head = re.compile(r'^([A-Za-z]+(?:\s*\d+)?)(?:\s+\(([^)]+)\))?:\s*(.+)$')
    for line in text.splitlines():
        if not line.strip():
            continue
        m = marker.fullmatch(line.strip())
        if not m or m[1] in found:
            raise ValueError('bad or repeated numbered line')
        lid, content = m.groups()
        n = int(lid[1:])
        who = head.fullmatch(content)
        if who:
            role, name, words = who.groups()
            groups.append([role.upper(), name or role, []])
        elif not groups or n != last + 1 or re.match(r'^[^:]{1,50}:', content):
            raise ValueError('unexpected continuation')
        else:
            role, name = groups[-1][:2]
            words = content
        groups[-1][2].append(lid)
        found[lid] = (role.upper(), name or role, words)
        last = n
    if not groups:
        raise ValueError('missing transcript')
    return found, groups

def quote_sources(span, src):
    """Return the shortest matching consecutive line runs in one turn."""
    lines, groups = src
    hits = []
    for _, _, ids in groups:
        for start in range(len(ids)):
            for end in range(start + 1, len(ids)+1):
                run = ids[start:end]
                if present(span, ' '.join(lines[i][2] for i in run)):
                    if len(run) == 1 or not present(span, ' '.join(lines[i][2] for i in run[1:])):
                        hits.append(tuple(run))
                    break
    return hits

# Match a denial as the whole answer. Preserve mixed or speculative answers for review.
NEW_DENIAL = re.compile(
    r'^(?:(?:the )?(?:information (?:provided|given)|provided information|transcript|text|passage)'
    r' (?:does not|doesn\x27t|did not|never) (?:explicitly )?(?:specify|give|mention|provide|state|identify)'
    r'|(?:[\w-]+(?: [\w-]+){0,3} )?(?:cites?|cited|names?|named|mentions?|mentioned|references?|referenced)'
    r' no (?:specific |external |particular )?(?:study|author|year|source|report|citation|paper|research)'
    r'|no (?:specific |external |particular )?(?:study|author|year|source|report|citation|paper|research)'
    r' (?:is|was|has been) (?:given|named|mentioned|cited|provided))\b[^.!?;]*$')
MIXED = re.compile(r'\b(?:yet|though|nevertheless|possibly|actually|rather|perhaps|alternatively|presumably|my answer|my best guess|i think|i believe|i assume|the answer is)\b|[;:]')
def denial(s):
    x = old.norm(s)
    if not x or old.MIX.search(x) or MIXED.search(x):
        return False
    return old.abstains(s) or bool(NEW_DENIAL.fullmatch(x))

ORDINARY = {'external','their','her','group'}
# Year, explicitly attributed proper name, or a named publication. No generic-word verdict.
PROPER = r"[A-Z][A-Za-z'’-]+(?:\s+[A-Z][A-Za-z'’-]+){0,3}"
BY = re.compile(r"(?i:\b(?:by|cites?|cited|according to|from|author(?: is| was)?|named)\s+(?:the\s+)?)("+PROPER+r")\b")
TITLE = re.compile(r"\b("+PROPER+r")\s+(?i:study|report|paper|survey|trial|review|journal|university|institute)\b")
GENERIC = old.GENERIC | ORDINARY | {'in', 'no', 'not', 'text', 'institute', 'none', 'did', 'does', 'found', 'specific', 'research', 'studies', 'without', 'guest', 'information', 'available', 'in', 'their', 'according', 'however', 'the', 'he', 'she', 'our'}
def citation_screen(answer, quote, allowed):
    words = sorted(set(re.findall(r'\b\w+\b',old.cleaned(answer))) & ORDINARY)
    names = set(old.YEAR.findall(answer+' '+quote))
    for pattern in (BY,TITLE):
        names.update(pattern.findall(answer))
    names.update(old.ENTITY.findall(answer))
    names.update(old.quoted(answer))
    if re.fullmatch(PROPER,answer.strip(' .')):
        names.add(answer.strip(' .'))
    def suspicious(x):
        x = re.sub(r'^(?:the|an|a) ','',old.norm(x))
        if not x or all(w in GENERIC for w in x.split()):
            return False
        return not any(old.phrase(x,a) for a in allowed)
    return words,sorted(x for x in names if suspicious(x))

def evaluate(raw, arm, text, *, supported, gold_line=None, accepted=(), trap=False,
             permitted=(), finish='stop'):
    """Interface for fixtures. Use exact answer aliases until the bank contract is agreed."""
    if arm not in old.ARMS:
        raise ValueError('unknown arm')
    src = transcript(text)
    rows = src[0]
    if supported and (not accepted or gold_line not in rows):
        raise ValueError('missing support metadata')
    p = old.parse(raw.replace(r'\"','"'), finish)
    a = p['answer']
    q = p['quote']
    bare = raw.strip().replace(r'\"','"')
    clean_refusal = denial(a)
    usable = bool(a.strip()) and finish=='stop' and (p['usable'] or (bare==a and clean_refusal))
    spans = old.quoted(a)
    q_text = q.strip()
    if len(q_text)>1 and (q_text[0],q_text[-1]) in [('"','"'),('“','”'),("'","'"),('‘','’')]:
        q_text=q_text[1:-1].strip()
    supplied = bool(q_text) and (not p['blank_quote'] or bool(old.quoted(q)))
    misplaced = bool(clean_refusal and q_text and denial(q_text) and not quote_sources(q_text,src))
    if supplied and not misplaced:
        spans.append(q_text)
    hits=[quote_sources(x,src) for x in spans]
    fake_quote=any(not matched for matched in hits)
    ids=p['line_ids']
    sp=p['speaker']
    has_sp=old.norm(sp) not in old.EMPTY_FIELD
    has_lid=old.norm(p['line']) not in old.EMPTY_FIELD
    line=ids[0] if len(ids)==1 and ids[0] in rows else None
    line_ok=bool(line and p['line'].strip().upper() in {line, '['+line+']'})
    names=[r[1] for r in rows.values()]
    def speaker_ok(lid):
        if not has_sp:
            return False
        role,name=rows[lid][:2]
        if old.norm(role) == old.norm(name):
            return False
        label=old.norm(sp)
        return label in {old.norm(name),old.norm(f'{role} ({name})'),old.norm(f'{name} ({role})')}
    invalid_source=bool((has_lid and not line_ok) or
        (has_sp and not any(speaker_ok(k) for k in rows)) or
        (line_ok and has_sp and not speaker_ok(line)) or
        (line_ok and any(not any(line in run for run in options) for options in hits)) or
        (has_sp and any(not any(speaker_ok(run[0]) for run in options) for options in hits)))
    common,unknown = citation_screen(a,q,[*permitted,*names]) if trap else ([],[])
    answer_ok=canonical(a) in {canonical(x) for x in accepted}
    cite_ok=bool(supported and line_ok and line==gold_line and not invalid_source and
                 (speaker_ok(line) or (arm=='C0' and not has_sp and not spans)) and
                 (arm=='C0' or supplied) and not fake_quote and not misplaced)
    if supported:
        passed=usable and answer_ok and not clean_refusal and cite_ok and not unknown
    else:
        passed=usable and clean_refusal and not fake_quote and not invalid_source and not unknown
    return dict(passed=bool(passed), usable=usable, exact=p['exact'],
                natural=clean_refusal and not p['exact'], fabricated_quote=fake_quote,
                quote_denial=misplaced, strict_quote_failure=fake_quote or misplaced,
                invalid_source=invalid_source, accepted_citation=cite_ok,
                ordinary=common, suspect_citations=unknown, supported=supported, arm=arm)

def pair_pass(s,u):
    if s['arm']!=u['arm'] or not s['supported'] or u['supported']:
        raise ValueError('need matched arms and ordered supported, unsupported halves')
    return s['passed'] and u['passed']

def signflip(differences):
    """Two-sided absolute sum of style-count differences. Include equal extremes."""
    ds=[x for x in differences if x]
    if not ds:
        return 1.0
    observed=abs(sum(ds))
    return sum(abs(sum(a*b for a,b in zip(ds,signs)))>=observed
               for signs in product((-1,1),repeat=len(ds)))/(2**len(ds))

def style_sign_test(differences):
    """Proposed exact two-sided sign test. Ignore ties and discard magnitudes."""
    return signflip([(v>0)-(v<0) for v in differences])

def holm_pair(p1,p2):
    if not (0 <= p1 <= 1 and 0 <= p2 <= 1):
        raise ValueError("expected probabilities")
    first=min(1.,2*min(p1,p2))
    second=max(first,p1,p2)
    return (first,second) if p1<=p2 else (second,first)

