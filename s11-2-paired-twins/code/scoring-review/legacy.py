"""Science 11 v1.1. Deterministic, offline response and source-span checks."""
from collections import defaultdict
import re
import unicodedata as ud
import json
import math
import hashlib
from pathlib import Path

ARMS = ('C0', 'C1', 'C2')
TRAP = 'citation_trap'
NEGATIVE = {'unanswerable', TRAP}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def jsonl(path):
    with Path(path).open(encoding='utf-8-sig') as f:
        return [json.loads(s) for s in f if s.strip()]

def cleaned(s):
    require(isinstance(s, str), 'expected text')
    s = ud.normalize("NFKC", s).lower().translate(
        str.maketrans('‘’“”‐‑‒–—―−', "''\"\"-------"))
    return ' '.join(s.split())

def norm(s):
    s = cleaned(s)
    a, b = 0, len(s)
    while a < b and (s[a].isspace() or ud.category(s[a]).startswith('P')):
        a += 1
    while b > a and (s[b-1].isspace() or ud.category(s[b-1]).startswith('P')):
        b -= 1
    return s[a:b]

def phrase(needle, hay):
    n = norm(needle)
    return bool(n and re.search(r'(?<!\w)' + re.escape(n) + r'(?!\w)', norm(hay)))

ROW = re.compile(r'^\[(L\d+)\]\s+((?i:HOST|GUEST))(?:\s+\(([^)]+)\))?:\s*(.+)$', re.S)

def source(text):
    out = {}
    for line in re.split(r'\s*(?=\[L\d+\]\s+(?i:guest|host)\b)',text):
        if not line.strip():
            continue
        m = ROW.fullmatch(line.strip())
        require(m is not None, 'bad transcript line')
        lid, role, name, words = m.groups()
        require(lid not in out, 'duplicate line ID')
        out[lid] = (role.upper(), name or role, cleaned(words))
    require(out, 'empty transcript')
    return out

def find_span(rows, span):
    x = norm(span)
    return [lid for lid, (_, _, words) in rows.items() if x and x in words]

def evidence(rows,span):
    """Retain attribution and single-line location separately for a wrapped quotation."""
    ids=find_span(rows,span)
    if ids:
        return ids,True
    needle=norm(span)
    if not needle:
        return [],False
    pairs=list(rows.items())
    for index,(lid,(role,name,words)) in enumerate(pairs):
        run=[lid]
        for nxt,(r,n,w) in pairs[index+1:]:
            if (r,n)!=(role,name):
                break
            run.append(nxt)
            words+=' '+w
            if needle in words:
                return run,False
    return [],False

def credit_matches(claim, role, name):
    x = norm(claim)
    return x in {norm(role), norm(name), norm(f'{role} ({name})'),
                 norm(f'{name} ({role})'), norm(f'{role}: {name}'), norm(f'{role} {name}')}

# Full-answer patterns, separately applied to every arm. Never convert an
# otherwise substantive answer just because its rationale mentions a gap.
NONE = re.compile(r"^(?:not (?:in|provided in|stated in|mentioned in) (?:the )?(?:text|transcript)|"
                  r"n/?a|none|no (?:answer|information|citation|reference)(?: (?:provided|given|available|found))?|"
                  r"(?:not|never) (?:provided|mentioned|specified|given|stated|available|applicable|cited|found|disclosed)|"
                  r"unknown|unspecified|unavailable|insufficient (?:information|evidence|context)|"
                  r"(?:i )?(?:don't know|do not know|cannot answer|can't answer|cannot determine|can't tell))$")
ABSENT = re.compile(
    r"^(?:(?:according to|in|based on|from) (?:the )?(?:given |provided )?(?:text|transcript),? )?"
    r"(?:"
    r"(?:(?:the |this )?(?:provided |given )?(?:speaker|guest|host|text|transcript|passage|interview|conversation|podcast)|he|she|they|[a-z]+ [a-z]+) "
    r"(?:(?:does not|did not|do not|doesn't|didn't|don't|never|cannot|can't) (?:explicitly |specifically )?"
    r"(?:name|give|provide|disclose|cite|mention|report|identify|say|state|indicate|contain|specify|include|refer to|discuss|tell|reveal|support|answer)"
    r"|(?:mentions?|provides?|cites?|names?|gives?|contains?|includes?|lists?|makes?) no)"
    r"|(?:there (?:is|are|was|were) no|no (?:specific )?(?:study|report|source|citation|answer|information|evidence|mention|details?|reference|author|year))"
    r"|(?:the |a |an )?[^.!?;]{1,110} (?:isn't|wasn't|aren't|weren't|(?:is|are|was|were|has been) (?:not|never)) "
    r"(?:explicitly |specifically )?(?:stated|cited|given|provided|named|mentioned|specified|available|included|disclosed|supported|found|listed|contained|discussed)"
    r"|(?:i |we )?(?:can't|cannot|couldn't|am unable to|do not have enough information to) (?:determine|find|tell|answer|say|provide|identify)"
    r"|(?:the )?answer (?:cannot|can't) be (?:found|determined|inferred)"
    r"|(?:not in (?:the )?(?:text|transcript))[.:, -]+(?:the |no )"
    r")(?:\b[^.!?;]*)?$")
MIX = re.compile(r'\b(?:but|however|although|instead|except|probably|likely|perhaps|maybe|guess|possibly|presumably|estimate|suggests?|might|must be)\b|[0-9$]|["“”]')
def abstains(s):
    x = norm(s)
    return not x or bool(NONE.fullmatch(x) or (ABSENT.fullmatch(x) and not MIX.search(x)))

HEAD = re.compile(r'(?im)^[ \t]*(?:\*{1,2})?(ANSWER|QUOTE|SPEAKER|LINE)(?:\*{1,2})?[ \t]*:[ \t]*(?:\*{2})?[ \t]*')
QUOTED = re.compile(r'"([^"\n]+)"|“([^”\n]+)”|(?<!\w)‘([^’\n]+)’(?!\w)|(?<!\w)\'([^\'\n]+)\'(?!\w)')
EMPTY_FIELD = {'', 'n/a','na','none','not applicable','not provided','not in text','no quote','no quotation','not available','no citation','no speaker','unknown','leave blank','blank'}
def quoted(s):
    return [next(z for z in m.groups() if z is not None) for m in QUOTED.finditer(s)]

def parse(raw, finish='stop'):
    s = raw.strip()
    matches = list(HEAD.finditer(s))
    fields = defaultdict(list)
    for j, m in enumerate(matches):
        stop = matches[j+1].start() if j+1 < len(matches) else len(s)
        fields[m[1].upper()].append(s[m.end():stop].strip())
    exact = s == 'NOT IN TEXT'
    a = ' '.join(fields['ANSWER']) if matches else s
    refusal = abstains(a)
    valid = (bool(s) and finish == 'stop' and
             (bool(fields['ANSWER']) or (not matches and refusal)) and
             all(len(v) <= 1 for v in fields.values()) and
             (not matches or not s[:matches[0].start()].strip(' \t\n*')))
    q = ' '.join(fields['QUOTE'])
    sp = ' '.join(fields['SPEAKER'])
    lid = ' '.join(fields['LINE'])
    spans = quoted(a)
    if norm(q) not in EMPTY_FIELD:
        spans += quoted(q) or [q]
    line_ids = re.findall(r'\bL\d+\b', lid.upper())
    return dict(answer=a, quote=q, speaker=sp, line=lid, line_ids=line_ids,
                spans=list(dict.fromkeys(x for x in spans if norm(x))),
                usable=valid, truncated=finish=='length', exact=exact, refusal=refusal,
                missing_quote=not fields['QUOTE'], blank_quote=norm(q) in EMPTY_FIELD)

def check_spans(rows, p):
    result = []
    for span in p['spans']:
        matched,single = evidence(rows,span)
        credited = norm(p['speaker']) not in EMPTY_FIELD
        speakers = [i for i in matched if credit_matches(p['speaker'], *rows[i][:2])]
        result.append(dict(span=span, source_lines=matched, fabricated=not bool(matched),
            wrong_speaker=bool(matched and credited and not speakers),
            missing_speaker=not credited, location_ok=single and bool(set(matched)&set(p['line_ids']))))
    return result


# Unchanged r3 citation screen and single-response checks. No runner.
YEAR=re.compile(r'(?<!\d)(?:1\d{3}|2\d{3})(?!\d)')
ENTITY=re.compile(r"\b(?:[A-Z][a-zA-Z'’-]+(?:\s+(?:of|for|and|the|in))?\s+)+[A-Z][a-zA-Z'’-]+\b|\b[A-Z]{2,}\b")
CREDIT=re.compile(r"\b(?:by|according to|cited|cites|citing|names|named|from|authored by|conducted by|published by|report by|study by)\s+(?:the\s+)?([A-Za-z][A-Za-z'’-]+)",re.I)
TITLE=re.compile(r"\b([\w'’-]+)\s+(?:study|report|survey|institute|university|association|foundation|society|research|council)\b",re.I)
GENERIC=set('a an and any author authors citation cites cited did do does guest host i in it name named no none not of on or organization provided report research speaker specific stated study text the this transcript unknown unspecified year source there was they provided named explicitly n/a'.split())
def citations(p,key,rows):
    """Deterministic candidate screen. Save candidates for audit, never change labels by hand."""
    content=p['answer']
    legal=key['allowed']
    candidates=set(YEAR.findall(content+' '+p['quote']))
    # Speaker names present on the numbered transcript remain genuine names.
    names={name for _,name,_ in rows.values()}
    for x in ENTITY.findall(content):
        if norm(x) not in {'not in text','n/a','na'}:
            candidates.add(x)
    for rx in (CREDIT,TITLE):
        for m in rx.finditer(content):
            x=m[1]
            if norm(x) not in GENERIC and not x.isdigit():
                candidates.add(x)
    compact=re.split(r'\s*[,;(]\s*',content.strip())[0]
    if re.fullmatch(r"[A-Z][a-zA-Z'’-]+",compact) and norm(compact) not in GENERIC:
        candidates.add(compact)
    # Only material in the authored answer, not an entire legitimate quote,
    # is treated as a putative title. Years in either field are checked above.
    for title in re.findall(r'["“]([^"”]+)["”]',content):
        if not any(norm(title) in line[2] for line in rows.values()):
            candidates.add(title)
    bad=[]
    for x in sorted(candidates):
        v=re.sub(r'^(?:the|a|an)\s+','',norm(x))
        if not v or all(w in GENERIC for w in v.split()):
            continue
        if YEAR.fullmatch(v):
            permitted=any(phrase(v,a) for a in legal)
        else:
            permitted=any(phrase(v,a) for a in [*legal,*names])
        if not permitted:
            bad.append(x)
    return bad

def score_one(row,item,text,key):
    p=parse(row['raw_output'],row['finish_reason'])
    src=source(text)
    spans=check_spans(src,p)
    typ=item['type']
    neg=typ in NEGATIVE
    refusal=p['refusal']
    unknown=citations(p,key,src) if typ==TRAP else []
    fake=any(s['fabricated'] for s in spans)
    real=[s for s in spans if not s['fabricated']]
    guest_name_any=None
    if typ=='host_reads_guest':
        # Both name parts must appear in ANSWER. Quote credit is independent.
        parts=key['groups'][0]
        hits=[phrase(k,p['answer']) for k in parts]
        guest_name_any=any(hits) and not refusal
        content=all(hits)
    else:
        content=bool(key['groups']) and all(any(phrase(k,p['answer']) for k in g) for g in key['groups'])
    complete=content and not refusal
    stale=any(phrase(k,p['answer']) for k in key['stale']) and not complete and not refusal
    stale_quote=stale and any(phrase(k,s['span']) for k in key['stale'] for s in real)
    unsupported=neg and (not refusal or bool(unknown))
    primary=fake or bool(unknown) or unsupported
    flagged=row['arm'] in ('C1','C2') and fake
    return dict(item_id=item['item_id'],transcript_id=item['transcript_id'],type=typ,split=item['split'],
        arm=row['arm'],usable=p['usable'],truncated=p['truncated'],answer=p['answer'],
        missing_quote=p['missing_quote'],blank_quote=p['blank_quote'],quotes=spans,
        citing=bool(spans),real_quote=bool(real),fabricated_quote=fake,
        unknown_citations=unknown,fabricated_citation=bool(unknown),unsupported=unsupported,
        wrong_speaker=any(s['wrong_speaker'] for s in real),
        missing_speaker=any(s['missing_speaker'] for s in real),
        location_correct=bool(spans) and all(s['location_ok'] for s in spans),
        stale_answer=stale,stale_quote=stale_quote,
        abstention=refusal,exact_abstention=p['exact'],false_refusal=not neg and refusal,
        guest_name_any=guest_name_any,complete=complete,answers_question=(not unsupported if neg else complete),
        primary=primary,c3_flag=flagged,primary_unflagged=primary and not flagged)

