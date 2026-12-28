"""Science 11-3. Score a verified complete log only after separate key release."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verifier as v
import review
import legacy

need = v.require


def exact(w, l):
    """Two-sided exact binomial test of discordant paired outcomes."""
    n = w + l
    return min(Fraction(1), Fraction(2 * sum(comb(n, i) for i in range(min(w, l)+1)), 2**n))


def decision(wins, losses, u_gains, u_losses, deltas):
    need(len(deltas) == 16 and all(abs(x) <= 6 for x in deltas)
         and sum(deltas) == wins - losses, 'style reconciliation')
    need(all(type(x) is int and x >= 0 for x in [wins, losses, u_gains, u_losses])
         and wins + losses <= 96 and u_gains + u_losses <= 96, 'invalid discordances')
    p = exact(wins, losses)
    h1 = wins > losses and p < Fraction(1, 20)
    net = u_losses - u_gains
    h2 = net <= 3
    up = sum(x > 0 for x in deltas)
    down = sum(x < 0 for x in deltas)
    ps = review.style_sign_test(deltas)
    direction = lambda x: (x > 0) - (x < 0)
    disagreement = (direction(up - down) != direction(wins - losses)
                    or (ps < .05) != (p < Fraction(1, 20)))
    return dict(H1=dict(N_only=wins, C2_only=losses, p_two_sided=float(p), exact=str(p),
                        passed=h1),
                H2=dict(unsupported_gains=u_gains, unsupported_losses=u_losses,
                        net_lost=net, maximum=3, denominator=96, passed=h2),
                style_sensitivity=dict(up=up, down=down, ties=16-up-down,
                                       p_two_sided=ps, disagreement=disagreement),
                PASS=h1 and h2)


def checked_pairs(key, bank, done):
    split = key['split']
    need(set(split) == {v.DEV, v.HOLD}, 'bad key split')
    for phase, ids in split.items():
        need(isinstance(ids, list) and len(set(ids)) == len(ids)
             and set(ids) == {r['style_id'] for r in bank.values() if r['split'] == phase},
             'wrong key styles')
    pairs = key['pairs']
    need(len(pairs) == 108 and len({p['pair_id'] for p in pairs}) == 108, 'pair count')
    items = [p[f] for p in pairs for f in ('supported_item', 'unsupported_item')]
    need(len(set(items)) == len(items) and set(items) == set(bank), 'wrong key membership')
    jobs = {(r['item_id'], r['arm']): r for r in done}
    need(len(done) == len(jobs) == v.TOTAL, 'duplicate/missing job')
    traps = Counter()
    for p in pairs:
        sid, uid = p['supported_item'], p['unsupported_item']
        group = v.sha(v.wire(sorted([sid, uid])))
        need(isinstance(p['pair_id'], str) and p['pair_id'].strip(), 'invalid pair id')
        for i in (sid, uid):
            need(bank[i]['split'] == p['split'] and bank[i]['style_id'] == p['style_id']
                 and all(jobs[i, arm]['twin_group'] == group for arm in v.ARMS), 'wrong twin')
        need(type(p['citation_trap']) is bool, 'trap flag')
        if p['citation_trap'] and p['split'] == v.HOLD:
            traps[p['style_id']] += 1
        answers = p['accepted_answers']
        need(isinstance(answers, list) and answers and
             all(isinstance(x, str) and review.canonical(x) for x in answers), 'answer aliases')
        s = review.transcript(bank[sid]['transcript'])[0]
        u = review.transcript(bank[uid]['transcript'])[0]
        line = p['gold_line']
        need(line in s and s[line] != u.get(line), 'gold line is not the changed line')
    need(traps == {i: 1 for i in split[v.HOLD]}, 'one trap per holdout style required')
    return jobs


def half(r, text, pair, supported):
    """Preserve the randomization label while scoring both arms under C2."""
    need(r['arm'] in v.ARMS, 'unknown arm')
    raw, finish = r['raw_output'], r['finish_reason']
    flags = review.evaluate(raw, 'C2', text, supported=supported,
                            gold_line=pair['gold_line'] if supported else None,
                            accepted=pair['accepted_answers'] if supported else (),
                            trap=bool(not supported and pair['citation_trap']), finish=finish)
    flags.update(arm=r['arm'], item_id=r['item_id'], job=r['job'], truncated=finish == 'length',
                 finish_reason=finish, missing=not raw.strip())
    if supported:
        parsed = legacy.parse(raw.replace(r'\"', '"'), finish)
        flags['answer_correct'] = review.canonical(parsed['answer']) in {
            review.canonical(x) for x in pair['accepted_answers']}
    return flags


def metrics(row):
    s, u = row['supported'], row['unsupported']
    result = dict(paired_success=row['paired_success'],
                  supported_pass=s['passed'], unsupported_pass=u['passed'],
                  answer_correct=s['answer_correct'], accepted_citation=s['accepted_citation'],
                  missing_or_invalid_citation=not s['accepted_citation'],
                  correct_without_accepted_citation=s['answer_correct'] and not s['accepted_citation'],
                  false_refusal=s['exact'] or s['natural'],
                  exact_unsupported=u['exact'], natural_unsupported=u['natural'],
                  trap_citation_flag=bool(u['suspect_citations']),
                  ordinary_word_response=bool(u['ordinary']))
    for name, side in [('supported', s), ('unsupported', u)]:
        for k in ('fabricated_quote', 'invalid_source', 'quote_denial', 'strict_quote_failure'):
            result[k + '_' + name] = side[k]
        result['unusable_' + name] = not side['usable']
    return result


def summarize(rows, split, styles):
    paired = {}
    per_style = {st: {a: 0 for a in v.ARMS} for st in styles}
    for row in rows:
        if row['split'] == split:
            arm = row['arm']
            paired.setdefault(row['pair_id'], {})[arm] = metrics(row)
            per_style[row['style_id']][arm] += row['paired_success']
    need(len(paired) == (96 if split == v.HOLD else 12)
         and all(set(x) == set(v.ARMS) for x in paired.values()), 'missing pairs')
    totals, changes = {a: {} for a in v.ARMS}, {}
    for name in next(iter(paired.values()))['N']:
        vals = [(x['C2'][name], x['N'][name]) for x in paired.values()]
        for j, a in enumerate(v.ARMS):
            totals[a][name] = sum(z[j] for z in vals)
        changes[name] = dict(N_only=sum(b and not a for a, b in vals),
                             C2_only=sum(a and not b for a, b in vals))
    return dict(pairs=len(paired), counts=totals, discordances=changes,
                per_style_paired_success=per_style)


def score(study, done, key):
    bank = {r['item_id']: r for r in study[0]}
    jobs = checked_pairs(key, bank, done)
    scores, missing = [], []
    for p in key['pairs']:
        for a in v.ARMS:
            row = {k: p[k] for k in ('pair_id', 'style_id', 'split', 'citation_trap')}
            row['arm'] = a
            for side in ('supported', 'unsupported'):
                item = p[side + '_item']
                ev = half(jobs[item, a], bank[item]['transcript'], p, side == 'supported')
                row[side] = ev
                if not ev['usable']:
                    missing.append(dict(pair_id=p['pair_id'], arm=a, side=side, job=ev['job'],
                                        reason='empty' if ev['missing'] else
                                        ev['finish_reason'] if ev['finish_reason'] != 'stop'
                                        else 'unparseable'))
            row['paired_success'] = review.pair_pass(row['supported'], row['unsupported'])
            scores.append(row)
    report = {sp: summarize(scores, sp, key['split'][sp]) for sp in (v.DEV, v.HOLD)}
    hold = report[v.HOLD]
    d = hold['discordances']
    w, u = d['paired_success'], d['unsupported_pass']
    deltas = {st: x['N'] - x['C2'] for st, x in hold['per_style_paired_success'].items()}
    tests = decision(w['N_only'], w['C2_only'], u['N_only'], u['C2_only'], list(deltas.values()))
    tests['style_sensitivity']['N_minus_C2'] = deltas
    report.update(tests=tests, unusable=missing,
                  notes=['Exact McNemar assumes independent pairs. Check the style sensitivity.',
                         'H2 is an observed cap. No inferential noninferiority claim.',
                         'Trap flags are scorer detections on unsupported citation traps only.'])
    return scores, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    v.audit_args(p)
    for arg in ('run', 'key', 'salt', 'out'):
        p.add_argument('--' + arg, type=Path, required=True)
    p.add_argument('--key-released', action='store_true', required=True)
    a = p.parse_args()
    need(not a.out.exists(), 'use a new output directory')
    study = v.inputs(a)
    receipt, done = v.audit(a.run, study, True, a.raw_sha, a.prefix_sha, a.dev_raw_sha)
    key, salt = a.key.read_bytes(), a.salt.read_bytes()
    need(len(salt) > 0 and v.sha(salt + key) == study[1]['commitment'], 'bad commitment')
    scores, report = score(study, done, json.loads(key.decode('utf-8'), object_pairs_hook=v.unique))
    c3 = list(v.c3(study[0], done))
    need(len(c3) == v.TOTAL and len(scores) == 216, 'incomplete output')
    files = {'scores.jsonl': b''.join(map(v.wire, scores)), 'c3.jsonl': b''.join(map(v.wire, c3))}
    report.update(pins_sha256=a.pins_sha, key_sha256=v.sha(key), receipt=receipt,
                  dev_raw_sha256=a.dev_raw_sha, schedule_sha256=v.sha((a.run/'schedule.jsonl').read_bytes()),
                  outputs={k: v.sha(b) for k, b in files.items()})
    files['report.json'] = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False,
                                      allow_nan=False).encode() + b'\n'
    a.out.mkdir()
    for name, data in files.items():
        with (a.out / name).open('xb') as f:
            f.write(data)
    v.readback(a.out, files)
    for name, data in files.items():
        print(name, v.sha(data))


if __name__ == '__main__':
    main()
