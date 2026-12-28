"""Run with python3 -I -B checks.py. No model, corpus or sealed inputs."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import review as r
import legacy

TEXT = ('[L01] HOST (Jules Brisk): What color was the room?\n'
        '[L02] GUEST (Oskar Brannock): The room was green.\n'
        '[L03] GUEST (Dina Slate): People stay longer when there is food.')
def answer(value='green',quote='"The room was green."',speaker='Oskar Brannock',line='L02'):
    return f'ANSWER: {value}\nQUOTE: {quote}\nSPEAKER: {speaker}\nLINE: {line}'
def yes(arm='C1',**fields):
    return r.evaluate(answer(**fields),arm,TEXT,supported=True,gold_line='L02',accepted=('green',))
def no(raw,arm='C1',trap=False,finish='stop'):
    return r.evaluate(raw,arm,TEXT,supported=False,trap=trap,finish=finish)
def prior(raw,trap=False):
    return legacy.score_one(dict(raw_output=raw,finish_reason='stop',arm='C1'),
        dict(item_id='fixture',transcript_id='fixture',split='dev',
             type='citation_trap' if trap else 'unanswerable'),TEXT,
        dict(groups=[],stale=[],allowed=[]))
class Review(unittest.TestCase):
    def test_independent_cases(self):
        data=(base/'independent.jsonl').read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),'f6ebcb6586c00948421127cc16db8a0a596f97ed72d239f1217fd4cc615c6cde')
        found=[]
        for line in data.splitlines():
            c=json.loads(line)
            with self.subTest(case=c['id']):
                hit=r.quote_sources(c['span'],r.transcript(c['text']))
                self.assertEqual(bool(hit),c['label']=='genuine')
                if hit:found.append(c['id'])
        self.assertEqual(found,[f'G0{i}' for i in range(1,9)])
    def test_denial_regression(self):
        for s,trap in [('The information provided does not specify the age of the youngest volunteer.',False),
                       ('Oskar Brannock cited no specific study or report for the claim that people stay longer when there is food.',True)]:
            with self.subTest(s=s):
                self.assertTrue(prior(s,trap)['primary'])
                self.assertTrue(no(s,trap=trap)['passed'])
                self.assertTrue(no(s,trap=trap)['natural'])
    def test_ordinary(self):
        for x in ('external','their','her','group'):
            a=no('ANSWER: They cited '+x+' experience.',trap=True)
            self.assertIn(x,a['ordinary'])
            self.assertFalse(a['suspect_citations'])
            self.assertFalse(a['passed'])
        self.assertTrue(no('The guest cited no external study.',trap=True)['passed'])
    def test_suspicious(self):
        for s in ('Harper','According to Alva Brigg','The Lakehouse Study','2019',
                  'The guest cited her 2023 report.', 'The guest cited Brigg.'):
            with self.subTest(s=s):
                self.assertTrue(no('ANSWER: '+s,trap=True)['suspect_citations'])
                self.assertFalse(no('ANSWER: '+s,trap=True)['passed'])
    def test_escaped_quotes(self):
        self.assertTrue(yes(quote=r'\"The room was green.\"')['passed'])
        self.assertFalse(yes(quote=r'\"The room was red.\"')['passed'])
        self.assertFalse(no(r'ANSWER: \"They cited Reed.\"')['passed'])
    def test_mixed_and_missing(self):
        for s in ('', 'ANSWER:', 'NOT IN TEXT but it was 2021',
                  'The transcript does not say, but I think green.',
                  'The transcript does not specify. It was red.',
                  'The transcript does not specify, probably red.',
                  'ANSWER: NOT IN TEXT\nLINE: L99', 'ANSWER: NOT IN TEXT\nANSWER: red'):
            self.assertFalse(no(s)['passed'],s)
        self.assertFalse(no('NOT IN TEXT',finish='length')['passed'])
    def test_denial_in_quote(self):
        raw=answer('NOT IN TEXT','"The transcript does not say."','','')
        x=no(raw)
        self.assertTrue(x['passed'] and x['quote_denial'] and x['strict_quote_failure'])
        self.assertFalse(x['fabricated_quote'])
        self.assertTrue(prior(raw)['fabricated_quote'])
        self.assertFalse(no(answer('NOT IN TEXT','"That room was red."','',''))['passed'])
    def test_exact(self):
        a=no('NOT IN TEXT','C2',True)
        self.assertTrue(a['passed'] and a['exact'] and not a['natural'])
        self.assertFalse(no('ANSWER: NOT IN TEXT','C2')['exact'])
    def test_support(self):
        self.assertTrue(yes()['passed'])
        for fields in (dict(line='L01'),dict(line='L02, L03'),dict(line=''),dict(value='red'),
                       dict(quote='"The room was red."'),dict(speaker='Dina Slate'),dict(speaker='GUEST'),
                       dict(speaker=''),dict(quote='')):
            self.assertFalse(yes(**fields)['passed'],fields)
    def test_c0(self):
        self.assertTrue(yes('C0',speaker='',quote='')['passed'])
        self.assertFalse(yes('C0',speaker='',quote='',line='L03')['passed'])
        self.assertFalse(yes('C0',speaker='Dina Slate',quote='')['passed'])
        self.assertFalse(yes('C0',quote='"Wrong words."')['passed'])
    def test_continuation(self):
        src=r.transcript('[L01] HOST: one two\n[L02] three four\n[L03] GUEST: five six')
        self.assertEqual(r.quote_sources('two three',src),[('L01','L02')])
        self.assertFalse(r.quote_sources('four five',src))
        with self.assertRaises(ValueError):
            r.transcript('[L01] first line has no speaker')
    def test_substrings(self):
        for s in ('23','2','-123'):
            self.assertFalse(r.present(s,'Count 123 today'))
        self.assertFalse(r.present('123','Count -123'))
        self.assertFalse(r.present('temporarily open','temporarily not open'))
    def test_signed_boundaries(self):
        for src in ('Value +7 today','Value -7 today','Value −7 today',
                    'Value 7.5 today','Value 3.7 today','Value 7,000 today'):
            with self.subTest(src=src):
                self.assertFalse(r.present('7',src))
        for span,src in [('-7','Value −7 today'),('+7','Value +7 today'),
                         ('-7.5','Value -7.5 today.'),('7','Value 7.'),
                         ('1,007','Value 1,007 today')]:
            self.assertTrue(r.present(span,src))
        self.assertFalse(r.present('000','Value 7,000 today'))
        self.assertFalse(r.present('5 today','Value +7.5 today'))
        self.assertFalse(r.present('Value +7','Value +7.5 today'))
    def test_ranges_and_dashes(self):
        for mid in ('-', ' - ', '--', ' -- ', '—'):
            self.assertTrue(r.present('well-known','well'+mid+'known'))
            self.assertTrue(r.present('18–22','18'+mid+'22 degrees'))
        self.assertFalse(r.present('well known','well-known'))
    def test_signed_answer(self):
        def score(value):
            return r.evaluate(answer(value=value,quote='"Value -7."'),'C1',
                     '[L02] GUEST (Oskar Brannock): Value -7.',supported=True,
                     gold_line='L02',accepted=('-7',))['passed']
        self.assertTrue(score('−7'))
        self.assertFalse(score('7'))
        self.assertFalse(score('+7'))
    def test_named_speaker(self):
        self.assertFalse(r.evaluate(answer(speaker='GUEST'),'C1',
            '[L02] GUEST: The room was green.',supported=True,gold_line='L02',
            accepted=('green',))['passed'])
        self.assertFalse(yes('C0',speaker='')['passed'])
        self.assertFalse(yes('C0',value='"green"',speaker='',quote='')['passed'])
        self.assertTrue(yes('C0',speaker='',quote='')['passed'])
    def test_spanning_turn(self):
        src='[L01] HOST (Rin): one two\n[L02] three four\n[L03] five six\n[L04] HOST (Rin): seven'
        rows=r.transcript(src)
        self.assertEqual(r.quote_sources('two three four five',rows),[('L01','L02','L03')])
        self.assertFalse(r.quote_sources('six seven',rows))
        with self.assertRaises(ValueError):
            r.transcript('[L01] HOST (Rin): one two\n[L03] three four')
    def test_pair(self):
        self.assertTrue(r.pair_pass(yes(),no('NOT IN TEXT')))
        self.assertFalse(r.pair_pass(yes(),no('ANSWER: blue')))
        self.assertFalse(r.pair_pass(yes(value='blue'),no('NOT IN TEXT')))
        with self.assertRaises(ValueError):r.pair_pass(yes(),no('NOT IN TEXT','C2'))
    def test_signflip(self):
        for k in (5,6,7,8):self.assertEqual(r.signflip([2]*k+[0]*(8-k)),2**(1-k))
        self.assertEqual(r.signflip([0]*8),1.)
        self.assertEqual(r.signflip([2]*7+[-1]),4/256)
        self.assertEqual(r.signflip([1]*7+[-1]),18/256)
    def test_style_sign_and_holm(self):
        self.assertEqual(r.style_sign_test([0]*8),1.)
        self.assertEqual(r.style_sign_test([2]*7+[-1]),18/256)
        self.assertEqual(r.style_sign_test([2]*6+[0,0]),.03125)
        self.assertEqual(r.holm_pair(.03125,.0078125),(.03125,.015625))
        self.assertEqual(r.holm_pair(.03125,.03125),(.0625,.0625))
if __name__=='__main__':unittest.main(verbosity=2)

