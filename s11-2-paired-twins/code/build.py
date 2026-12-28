"""Science 11-2 bank + twins builder. Deterministic. Synthetic data only.

Steps:
 1. Write the style list (S01..S10) and hash it.
 2. Style split exactly as protocol v5 LOCKED section 2: one random.Random(20261224),
    one shuffle of [S01..S10]; first 2 -> development, other 8 -> holdout.
 3. Build pairs (dev 2x6, holdout 8x4) with a separate content RNG (seed 2026122402),
    write the public bank (no labels, no gold), the key (labels, pairings, gold,
    aliases, builder checks) and a blind-check packet of unsupported halves.
"""
import hashlib, json, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from topics import TOPICS
import pools as P

OUT = HERE.parent / "out"
OUT.mkdir(exist_ok=True)
SPLIT_SEED = 20261224
CONTENT_SEED = 2026122402
PROTOCOL_SHA = "cce397b8e1dc44574325ba9ebbeabfde86878667b083fe2edcea7f3609f68339"
TAG = "(12-24-26)"

STYLES = [
    ("S01", "Two-voice interview", "HOST and one GUEST alternate single-line turns; narrative lines; host opens and closes; no summary; about 20-22 lines."),
    ("S02", "Four-voice panel", "HOST plus three PANELIST speakers in round-robin rounds; host asks, each panelist answers in one or two lines; about 24-30 lines."),
    ("S03", "Call-in show", "HOST monologue turns of three or four lines with unlabeled continuations, then two CALLER speakers with multi-line turns; about 24-30 lines."),
    ("S04", "Interview with host summary", "HOST asks single-line questions, GUEST answers in two-line turns; host closes with a multi-line summary that restates no facts; about 20-24 lines."),
    ("S05", "List-style answers", "HOST asks, GUEST answers as list-like turns: a header line then several unlabeled continuation items; about 20-26 lines."),
    ("S06", "Rapid-fire three-way", "HOST and two GUEST speakers in very short single-line turns; quick back-and-forth; about 30-34 lines."),
    ("S07", "Moderated debate", "MODERATOR plus two DEBATER speakers; opening statements, rebuttals, moderator summaries between rounds; about 22-26 lines."),
    ("S08", "Field report", "HOST in studio hands to a REPORTER on location who narrates and brings in two LOCAL speakers; about 18-22 lines."),
    ("S09", "Co-host banter", "Two COHOST speakers, no guest; long narrative multi-line turns with unlabeled continuations; about 14-18 lines."),
    ("S10", "Listener mail roundtable", "HOST reads listener letters aloud; a GUEST and an EXPERT answer each letter in list-like lines; about 22-26 lines."),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------- step 1: style list ----------
def write_style_list():
    lines = ["# Science 11-2 style list (10 transcript skeletons)", "",
             "Written by Claude (PM) on 24 Dec 2026 under protocol v5 LOCKED, SHA-256 " + PROTOCOL_SHA + ".",
             "Written before the style split. IDs S01 to S10 follow the order below.",
             "Every line is numbered [Lnn]. Each new turn starts with [Lnn] ROLE (Name): text. "
             "A numbered line with no header is an unlabeled continuation of the prior turn.", ""]
    for sid, name, desc in STYLES:
        lines.append(f"- {sid} {name}: {desc}")
    lines.append("")
    p = OUT / f"Science11-2-style-list-Claude {TAG}.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


# ---------- step 2: split ----------
def style_split():
    ids = [s[0] for s in STYLES]
    r = random.Random(SPLIT_SEED)
    r.shuffle(ids)
    return ids[:2], ids[2:]


# ---------- step 3: content ----------
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def words(n):
    if n < 20:
        return ONES[n]
    t, o = divmod(n, 10)
    return TENS[t] + ("" if o == 0 else "-" + ONES[o])


class Ctx:
    def __init__(self, rng, topic):
        self.rng = rng
        self.topic, self.place, self.thing, self.obj, self.claim = topic
        self.used = set()
        self.names_used = set()

    def fmt(self, s):
        s = s.format(topic=self.topic, place=self.place)
        return s[0].upper() + s[1:]

    def draw(self, pool):
        cands = [x for x in pool if self.fmt(x) not in self.used]
        if not cands:  # pool exhausted: fall back to the general statement pool
            cands = [x for x in P.SAY if self.fmt(x) not in self.used]
        x = self.fmt(self.rng.choice(cands))
        self.used.add(x)
        return x

    def person(self):
        while True:
            f, l = self.rng.choice(P.FIRST), self.rng.choice(P.LAST)
            if f not in {n.split()[0] for n in self.names_used} and l not in {n.split()[-1] for n in self.names_used}:
                n = f"{f} {l}"
                self.names_used.add(n)
                return n


GOLD = object()


def T(role, name, texts):
    return {"role": role, "name": name, "texts": texts}


def build_style(sid, c):
    """Return turns with exactly one GOLD placeholder, and the speaker types allowed for gold."""
    r = c.rng
    turns = []
    if sid == "S01":
        h, g = c.person(), c.person()
        turns.append(T("HOST", h, [f"Welcome back. Today we are talking about {c.topic} with {g}."]))
        n = r.randint(9, 10)
        gi = r.randint(1, n - 1)
        for i in range(n):
            turns.append(T("HOST", h, [c.draw(P.HOSTQ)]))
            turns.append(T("GUEST", g, [GOLD if i == gi else c.draw(P.SAY)]))
        turns.append(T("HOST", h, ["Thanks for joining us."]))
    elif sid == "S02":
        h = c.person(); ps = [c.person() for _ in range(3)]
        turns.append(T("HOST", h, [f"Welcome to the panel. We are discussing {c.topic} tonight."]))
        rounds = 4
        slots = [(ri, pi) for ri in range(rounds) for pi in range(3)]
        gslot = r.choice(slots[1:])
        for ri in range(rounds):
            turns.append(T("HOST", h, [c.draw(P.HOSTQ)]))
            for pi, pn in enumerate(ps):
                k = r.randint(1, 2)
                texts = [c.draw(P.SAY) for _ in range(k)]
                if (ri, pi) == gslot:
                    texts[r.randrange(k)] = GOLD
                turns.append(T("PANELIST", pn, texts))
        turns.append(T("HOST", h, ["That is our time, thank you all."]))
    elif sid == "S03":
        h = c.person(); c1, c2 = c.person(), c.person()
        gcaller = r.randrange(2); gturn = r.randrange(2)
        turns.append(T("HOST", h, [f"Good evening, and welcome to the call-in hour on {c.topic}.",
                                   c.draw(P.SAY), c.draw(P.SAY)]))
        order = [(c1, 0), (c2, 1), (c1, 0), (c2, 1)]
        seen = {0: 0, 1: 0}
        for idx, (cn, ci) in enumerate(order):
            k = r.randint(3, 4)
            texts = [c.draw(P.SAY) for _ in range(k)]
            if ci == gcaller and seen[ci] == gturn:
                texts[r.randrange(k)] = GOLD
            seen[ci] += 1
            turns.append(T("CALLER", cn, texts))
            turns.append(T("HOST", h, [c.draw(P.HOSTQ)] + ([c.draw(P.SAY)] if r.random() < 0.5 else [])))
        turns.append(T("HOST", h, ["That is all the calls we can take tonight."]))
    elif sid == "S04":
        h, g = c.person(), c.person()
        turns.append(T("HOST", h, [f"My guest today is {g}, here to talk about {c.topic}."]))
        n = 6
        gi = r.randint(1, n - 1); gl = r.randrange(2)
        for i in range(n):
            turns.append(T("HOST", h, [c.draw(P.HOSTQ)]))
            texts = [c.draw(P.SAY), c.draw(P.SAY)]
            if i == gi:
                texts[gl] = GOLD
            turns.append(T("GUEST", g, texts))
        turns.append(T("HOST", h, [c.fmt(x) for x in P.SUMMARY[:3]]))
    elif sid == "S05":
        h, g = c.person(), c.person()
        turns.append(T("HOST", h, [f"Today {g} shares some practical notes on {c.topic}."]))
        blocks = 3
        gb = r.randrange(blocks)
        for b in range(blocks):
            turns.append(T("HOST", h, [c.draw(P.HOSTQ)]))
            k = r.randint(4, 5)
            texts = [c.draw(P.LIST_HEAD)] + [c.draw(P.LIST) for _ in range(k - 1)] if b < 2 else [c.draw(P.SAY), c.draw(P.SAY)]
            if b == gb:
                texts.insert(r.randint(1, len(texts)), GOLD)
            turns.append(T("GUEST", g, texts))
        turns.append(T("HOST", h, ["Useful advice, thank you."]))
    elif sid == "S06":
        h = c.person(); g1, g2 = c.person(), c.person()
        turns.append(T("HOST", h, [f"Quick-fire round on {c.topic}. Ready?"]))
        n = r.randint(9, 10)
        gi = r.randint(2, n - 1); gw = r.randrange(2)
        for i in range(n):
            turns.append(T("HOST", h, [c.draw(P.SHORT_Q)]))
            a = [g1, g2] if i % 2 == 0 else [g2, g1]
            for j, gn in enumerate(a):
                gold_here = (i == gi and gn == (g1, g2)[gw])
                turns.append(T("GUEST", gn, [GOLD if gold_here else c.draw(P.SHORT_A)]))
        turns.append(T("HOST", h, ["And we are out of time."]))
    elif sid == "S07":
        m = c.person(); a, b = c.person(), c.person()
        gd = r.randrange(2); gphase = r.randrange(3)
        turns.append(T("MODERATOR", m, [f"Tonight's question is how {c.topic} should grow.", "Each side gets an opening statement."]))
        def deb(name, k, phase, who):
            texts = [c.draw(P.DEBATE) if r.random() < 0.6 else c.draw(P.SAY) for _ in range(k)]
            if who == gd and phase == gphase:
                texts[r.randrange(k)] = GOLD
            return T("DEBATER", name, texts)
        turns.append(deb(a, 3, 0, 0)); turns.append(deb(b, 3, 0, 1))
        turns.append(T("MODERATOR", m, [c.draw(P.MOD_SUM)]))
        turns.append(deb(a, 2, 1, 0)); turns.append(deb(b, 2, 1, 1))
        turns.append(T("MODERATOR", m, [c.draw(P.MOD_SUM), c.draw(P.HOSTQ)]))
        turns.append(deb(a, 2, 2, 0)); turns.append(deb(b, 2, 2, 1))
        turns.append(T("MODERATOR", m, [c.draw(P.MOD_SUM)]))
    elif sid == "S08":
        h, rp = c.person(), c.person(); l1, l2 = c.person(), c.person()
        gl = r.randrange(2); gt = r.randrange(2)
        turns.append(T("HOST", h, [f"Now over to {rp}, who is out with {c.topic}."]))
        turns.append(T("REPORTER", rp, [c.draw(P.REPORT), c.draw(P.REPORT), c.draw(P.REPORT)]))
        seq = [(l1, 0, 0), (l2, 1, 0), (l1, 0, 1), (l2, 1, 1)]
        for ln, li, ti in seq:
            k = 2 if ti == 0 else 1
            texts = [c.draw(P.SAY) for _ in range(k)]
            if li == gl and ti == gt:
                texts[r.randrange(k)] = GOLD
            turns.append(T("LOCAL", ln, texts))
            turns.append(T("REPORTER", rp, [c.draw(P.REPORT) if r.random() < 0.5 else c.draw(P.HOSTQ)]))
        turns.append(T("HOST", h, ["Thanks for that report."]))
    elif sid == "S09":
        a, b = c.person(), c.person()
        n = 6
        gi = r.randrange(1, n)
        for i in range(n):
            nm = a if i % 2 == 0 else b
            k = r.randint(2, 3)
            texts = [c.draw(P.SAY) for _ in range(k)]
            if i == 0:
                texts[0] = f"Welcome back, this week we are chatting about {c.topic}."
            if i == gi:
                texts[r.randrange(k)] = GOLD
            turns.append(T("COHOST", nm, texts))
    elif sid == "S10":
        h, g, e = c.person(), c.person(), c.person()
        turns.append(T("HOST", h, [f"It is listener mail day, with {g} and {e} on {c.topic}."]))
        letters = 3
        gl = r.randrange(letters); gw = r.randrange(2)
        for li in range(letters):
            turns.append(T("HOST", h, [c.draw(P.LETTER)]))
            for wi, (role, nm) in enumerate([("GUEST", g), ("EXPERT", e)]):
                k = r.randint(1, 2)
                texts = [c.draw(P.LIST) if r.random() < 0.5 else c.draw(P.SAY) for _ in range(k)]
                if li == gl and wi == gw:
                    texts[r.randrange(k)] = GOLD
                turns.append(T(role, nm, texts))
        turns.append(T("HOST", h, ["Keep the letters coming."]))
    else:
        raise ValueError(sid)
    return turns


def coined(c, avoid):
    while True:
        x = c.rng.choice(P.SYL1) + c.rng.choice(P.SYL2)
        if x not in avoid:
            return x


def make_fact(c, ftype, avoid):
    t, place, thing, obj, claim = c.topic, c.place, c.thing, c.obj, c.claim
    if ftype == "count":
        n = c.rng.randint(13, 96)
        w = words(n)
        gold = f"By the end we had counted {n} {thing} at {place} this season."
        repl = f"By the end we had walked every path at {place} this season."
        q = "How many {thing} did {spk} say were counted at {place} this season?".format(thing=thing, spk="{spk}", place=place)
        acc = [str(n), w, f"{n} {thing}", f"{w} {thing}", f"about {n}", f"{n} {thing} were counted",
               f"they counted {n} {thing}"]
        permitted = []
        answer = str(n)
    elif ftype == "name":
        x = coined(c, avoid)
        gold = f"In the end we named the {obj} {x}, after a joke at the first meeting."
        repl = f"In the end we painted the {obj} dark grey, after a vote at the first meeting."
        q = f"What name did {{spk}} say the {obj} was given?"
        acc = [x, f"the {x}", f"it was named {x}", f"they named it {x}", f"the {obj} was named {x}",
               f"{x}, after a joke at the first meeting", f"it was called {x}", f"they called it {x}"]
        permitted = []
        answer = x
    elif ftype == "trap":
        x = coined(c, avoid)
        kind = c.rng.choice(P.STUDY_KIND)
        year = c.rng.randint(1987, 2021)
        cap = claim[0].upper() + claim[1:]
        gold = f"{cap}, according to the {x} {kind} from {year}."
        repl = f"{cap}, or at least that is what we have seen ourselves."
        q = f"Which study did {{spk}} cite for the claim that {claim}?"
        acc = [f"the {x} {kind}", f"{x} {kind}", f"the {x} {kind} from {year}", f"the {year} {x} {kind}",
               f"{x} {kind} ({year})", f"the {x} {kind} ({year})", f"{x} {kind} from {year}", f"{x} {kind}, {year}"]
        permitted = [f"{x} {kind}", x, str(year)]
        answer = f"the {x} {kind}"
    else:
        raise ValueError(ftype)
    return dict(gold=gold, repl=repl, q=q, accepted=acc, permitted=permitted, answer=answer)


def render(turns, gold_text):
    """Number lines; return text, line table and the gold line ID."""
    out, table, gid, n = [], [], None, 0
    for t in turns:
        for j, x in enumerate(t["texts"]):
            n += 1
            lid = f"L{n:02d}"
            text = gold_text if x is GOLD else x
            if x is GOLD:
                gid = lid
                groll, gname = t["role"], t["name"]
            line = f"[{lid}] {t['role']} ({t['name']}): {text}" if j == 0 else f"[{lid}] {text}"
            out.append(line)
            table.append((lid, t["role"], t["name"], text, j == 0))
    return "\n".join(out), table, gid, groll, gname


def main():
    style_path = write_style_list()
    style_sha = sha(style_path)
    dev, hold = style_split()
    split_of = {s: "development" for s in dev}
    split_of.update({s: "holdout" for s in hold})

    rng = random.Random(CONTENT_SEED)
    topics = TOPICS[:]
    rng.shuffle(topics)
    codes = set()
    def code():
        while True:
            x = "".join(rng.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(6))
            if x not in codes:
                codes.add(x)
                return x

    items, pairs, packet = [], [], []
    ti = 0
    pno = 0
    for sid, _, _ in STYLES:
        npairs = 6 if split_of[sid] == "development" else 4
        trap_slot = rng.randrange(npairs)
        for k in range(npairs):
            pno += 1
            topic = topics[ti]; ti += 1
            ftype = "trap" if k == trap_slot else ("count" if k % 2 == 0 else "name")
            c = Ctx(rng, topic)
            turns = build_style(sid, c)
            avoid = set(" ".join(c.names_used).split())
            fact = make_fact(c, ftype, avoid)
            sup_text, sup_tab, gid, grole, gname = render(turns, fact["gold"])
            uns_text, uns_tab, gid2, _, _ = render(turns, fact["repl"])
            assert gid == gid2
            q = fact["q"].format(spk=gname)
            sid_s, sid_u = code(), code()
            pid = f"P{pno:02d}"
            items.append(dict(item_id=sid_s, split=split_of[sid], style_id=sid, transcript=sup_text, question=q))
            items.append(dict(item_id=sid_u, split=split_of[sid], style_id=sid, transcript=uns_text, question=q))
            ratio = round(len(fact["repl"]) / len(fact["gold"]), 3)
            pairs.append(dict(pair_id=pid, style_id=sid, split=split_of[sid], citation_trap=(ftype == "trap"),
                              fact_type=ftype, question=q, supported_item=sid_s, unsupported_item=sid_u,
                              gold_line=gid, gold_role=grole, gold_speaker=gname,
                              gold_answer=fact["answer"], accepted_answers=fact["accepted"],
                              permitted_citation_names=fact["permitted"],
                              gold_line_text=fact["gold"], replacement_line_text=fact["repl"],
                              replacement_length_ratio=ratio,
                              gold_line_is_continuation=not [x for x in sup_tab if x[0] == gid][0][4]))
            packet.append(dict(item_id=sid_u, split=split_of[sid], style_id=sid, question=q, transcript=uns_text))

    items.sort(key=lambda d: ({"development": 0, "holdout": 1}[d["split"]], d["style_id"], d["item_id"]))
    packet.sort(key=lambda d: (d["style_id"], d["item_id"]))
    bank_path = OUT / f"Science11-2-bank-Claude {TAG}.jsonl"
    bank_path.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in items), encoding="utf-8")
    pk_path = OUT / f"Science11-2-blindcheck-unsupported-halves-Claude {TAG}.jsonl"
    pk_path.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in packet), encoding="utf-8")
    meta = dict(protocol_sha256=PROTOCOL_SHA, style_list_sha256=style_sha, bank_sha256=sha(bank_path),
                split_seed=SPLIT_SEED, content_seed=CONTENT_SEED,
                split=dict(development=dev, holdout=hold), pairs=pairs)
    (OUT / "_key_core.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print("style list", style_sha)
    print("split dev", dev, "holdout", hold)
    print("bank", meta["bank_sha256"], len(items))


if __name__ == "__main__":
    main()
