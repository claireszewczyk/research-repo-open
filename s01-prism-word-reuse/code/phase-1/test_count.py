import json
import unittest
from collections import Counter
from count import measure, count


def fixture(scores=(80, 80, 50, 10)):
    rows = [dict(turn=0, role='user')]
    for i, score in enumerate(scores):
        rows.append(dict(turn=0, role='model', model_name=str(i), model_provider='demo',
                         score=score, if_chosen=i == 0))
    rows.append(dict(turn=1, role='user', content='hello'))
    rows.extend(dict(turn=1, role='model', model_name='0', model_provider='demo') for _ in range(2))
    return rows


def check(rows):
    result = Counter()
    measure(rows, result)
    return result


class CounterTests(unittest.TestCase):
    def test_top(self):
        for k in range(1, 5):
            c = check(fixture([80]*k + [79]*(4-k)))
            self.assertEqual(c[f'top_{k}'], 1)
            self.assertEqual(c['pairs_after_checks'], int(k == 2))

    def test_short(self):
        for n in (2,3,4):
            self.assertEqual(check(fixture()[:n+1]+fixture()[-3:])[f'pairs_with_{n}_replies'], 1)

    def test_invalid_scores(self):
        for x in (-1,0,101,None,80.0,True,'80'):
            self.assertEqual(check(fixture([80,80,x]))['score_fault'], 1)

    def test_bad_flags(self):
        for flags in [(False,False,True),(False,False,False),(True,True,False),(1,False,False)]:
            rows = fixture()
            for m, flag in zip(rows[1:],flags):
                m['if_chosen'] = flag
            c = check(rows)
            self.assertEqual((c['top_2'],c['choice_fault'],c['pairs_after_checks']), (1,1,0))

    def test_continuation(self):
        r = fixture()
        r[-1]['model_name'] = '1'
        self.assertEqual(check(r)['continuation_fault'], 1)
        r[2]['model_name'] = '0'
        self.assertEqual(check(r)['identity_fault'], 1)

    def test_no_followup(self):
        for value in ('', '   ', ' EMPTY STRING '):
            r = fixture()
            r[-3]['content'] = value
            self.assertEqual(check(r)['pair_empty_followup'],1)
        del r[-3]
        self.assertEqual(check(r)['pair_followup_fault'],1)

    def test_ignored_fields(self):
        r = fixture()
        r.append(dict(turn=2,role='user'))
        for m in r:
            if m['role']=='model':
                m['content'] = object()
            if m['turn'] > 0:
                m.update(score=object(), if_chosen=object())
        self.assertEqual(check(r),check(fixture()))

    def test_duplicate_and_digest(self):
        line = json.dumps(dict(conversation_id='dummy', conversation_history=fixture())).encode()
        with self.assertRaisesRegex(ValueError,'repeated'):
            count([line,line])
        with self.assertRaisesRegex(ValueError,'digest'):
            count([line])
