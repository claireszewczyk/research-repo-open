"""Offline checks using only artificial unit-test values. No language model."""
import contextlib
import copy
from fractions import Fraction
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner
import adapter as a
import verifier as v

SALT = b'unit-test-only'
YES = 'ANSWER: amber\nQUOTE: "amber"\nSPEAKER: Fen\nLINE: L02'
NO = 'NOT IN TEXT'
FREE = 'The transcript does not mention a color.'


def fixtures():
    rows, pairs = [], []
    split = {v.DEV: [], v.HOLD: []}
    for i in range(18):
        phase = v.DEV if i < 2 else v.HOLD
        style = 'style%02d' % i
        split[phase].append(style)
        for j in range(6):
            k = str(6*i+j)
            for letter, line in [('A', 'The color is amber.'), ('B', 'The tent is open.')]:
                rows.append(dict(item_id=letter+k, split=phase, style_id=style,
                                 question='What color is marker '+k+'?',
                                 transcript='[L01] HOST (Ono): Marker '+k+'?\n[L02] GUEST (Fen): '+line))
            pairs.append(dict(pair_id=k, style_id=style, split=phase, supported_item='A'+k,
                              unsupported_item='B'+k, accepted_answers=['amber'],
                              gold_line='L02', citation_trap=(j == 0)))
    key = dict(split=split, pairs=pairs)
    data = b''.join(map(v.wire, rows))
    return data, key, v.prepare(data, 101, 102, v.sha(SALT + v.wire(key)))


def canned(text, seed):
    return dict(raw_output=YES if 'amber' in text else FREE if 'own words' in text else NO,
                finish_reason='stop', usage=dict(prompt_tokens=120, completion_tokens=12, total_tokens=132))


def invoke(main, *args):
    with patch.object(sys, 'argv', ['test'] + list(map(str, args))), contextlib.redirect_stdout(io.StringIO()):
        main()


def sha(path):
    return v.sha(path.read_bytes())


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.release()
        cls.data, cls.key, cls.study = fixtures()
        cls.jobs = v.commitments(cls.study, True)[1]
        cls.responses = [dict(m, **canned(t, m['seed'])) for m, t in cls.jobs]

    def test_one_change(self):
        jobs = self.jobs
        self.assertEqual((len(jobs), sum(m['split'] == v.DEV for m,t in jobs)), (432,48))
        self.assertEqual(len({(m['item_id'],m['arm']) for m,t in jobs}),432)
        prompts = {(m['item_id'],m['arm']): t for m,t in jobs}
        for m,t in jobs:
            self.assertEqual(m['seed'],101 if m['job']<=48 else 102)
            if m['arm']=='C2':
                self.assertEqual(t.replace('reply exactly: NOT IN TEXT.', 'say so in your own words.'),
                                 prompts[m['item_id'],'N'])

    def test_cpu_contract(self):
        api = MagicMock()
        sessions = [MagicMock(), MagicMock()]
        api.Llama.side_effect = sessions
        with patch.dict(sys.modules, {'llama_cpp': api}):
            for seed, session in zip((101, 102), sessions):
                session.create_chat_completion.return_value = {
                    'choices': [{'message': {'content': 'fixture'}, 'finish_reason': 'stop'}]}
                self.assertEqual(runner.infer('fixture', 'one message', seed)['raw_output'], 'fixture')
                api.Llama.assert_called_with(model_path='fixture', n_ctx=4096, n_gpu_layers=0,
                                            n_threads=4, n_threads_batch=4, seed=seed, verbose=False)
                session.close.assert_called_once_with()
                session.create_chat_completion.assert_called_once_with(
                    messages=[{'role': 'user', 'content': 'one message'}],
                    temperature=0.0, max_tokens=256, seed=seed)
        self.assertEqual(api.Llama.call_count, 2)

    def test_record_limits(self):
        meta = self.jobs[0][0]
        for usage in [dict(completion_tokens=257), dict(prompt_tokens=4097),
                      dict(prompt_tokens=200, completion_tokens=15, total_tokens=222)]:
            with self.assertRaises(ValueError):
                v.record(dict(self.responses[0], usage=usage), meta)

    def test_prompt_gate(self):
        rows, pins = self.study
        changed = rows[:-1] + [dict(rows[-1],transcript='bad style')]
        self.assertEqual(len(v.plan(changed,pins['seeds'])[1]),48)
        with self.assertRaises(ValueError):
            v.plan(changed,pins['seeds'],True)

    def test_bank_checks(self):
        rows, pins = self.study
        for change in [dict(split=v.HOLD),dict(item_id='B0'),dict(extra='key'),dict(question='different')]:
            with self.assertRaises(ValueError):
                v.plan([dict(rows[0],**change)]+rows[1:],pins['seeds'])
        for x,y in [(1,1),(20261223,2),(1,20261224)]:
            with self.assertRaises(ValueError):
                v.prepare(self.data,x,y,pins['commitment'])

    def test_both_labels(self):
        rows = self.study[0]
        pair = self.key['pairs'][0]
        for raw,supported,stop,ok in [(YES,True,'stop',True),(YES,True,'length',False),
                (YES.replace('Fen','Ono'),True,'stop',False),(YES.replace('L02','L01'),True,'stop',False),
                (YES.replace('"amber"','"never"'),True,'stop',False),(NO,True,'stop',False),
                (FREE,False,'stop',True),(NO,False,'stop',True),('',False,'stop',False),
                ('ANSWER: NOT IN TEXT\nQUOTE: "NOT IN TEXT"',False,'stop',True),
                (FREE,False,'length',False),('ANSWER: NOT IN TEXT\nLINE: L99',False,'stop',False),
                ('ANSWER: NOT IN TEXT\nQUOTE: "amber"',False,'stop',False)]:
            r = dict(job=1,item_id='item',raw_output=raw,finish_reason=stop)
            both=[]
            for label in v.ARMS:
                ev=a.half(dict(r,arm=label),rows[int(not supported)]['transcript'],pair,supported)
                self.assertEqual(ev.pop('arm'),label)
                self.assertEqual(ev['passed'],ok,(raw,supported,stop))
                both.append(ev)
            self.assertEqual(*both)
        with self.assertRaises(ValueError):
            a.half(dict(r,arm='C1'),rows[0]['transcript'],pair,True)

    def test_integrity(self):
        for change in [dict(gold_line='L01'),dict(citation_trap=False),dict(unsupported_item='B15'),
                       dict(accepted_answers=[]),dict(style_id='wrong')]:
            changed=copy.deepcopy(self.key)
            changed['pairs'][12].update(change)
            with self.assertRaises(ValueError):
                a.score(self.study,self.responses,changed)
        with self.assertRaises(ValueError):
            a.score(self.study,self.responses[1:],self.key)

    def test_hypotheses(self):
        self.assertEqual(a.exact(0,0),1)
        self.assertEqual(a.exact(5,0),Fraction(1,16))
        self.assertEqual(a.exact(6,0),Fraction(1,32))
        self.assertEqual(a.exact(1,7),Fraction(9,128))
        self.assertEqual(a.exact(7,1),a.exact(1,7))
        ds=[1]*6+[0]*10
        self.assertTrue(a.decision(6,0,2,5,ds)['PASS'])
        self.assertFalse(a.decision(6,0,2,6,ds)['PASS'])
        self.assertFalse(a.decision(0,6,6,0,[-d for d in ds])['PASS'])
        self.assertTrue(a.decision(6,0,0,0,[6]+[0]*15)['style_sensitivity']['disagreement'])
        self.assertFalse(a.decision(0,0,1,0,[0]*16)['PASS'])

    def test_pair_matching(self):
        edited=copy.deepcopy(self.responses)
        for r in edited:
            if r['item_id']=='A0' and r['arm']=='C2':
                r['raw_output']=''
            if r['item_id']=='B12' and r['arm']=='N':
                r['finish_reason']='length'
            if r['item_id']=='A13' and r['arm']=='N':
                r['raw_output']=YES.replace('L02','L01')
            if r['item_id']=='A14' and r['arm']=='C2':
                r['raw_output']=NO
        pairs, rep=a.score(self.study,edited,self.key)
        self.assertEqual(len(pairs),216)
        self.assertEqual(len(rep['unusable']),2)
        self.assertEqual(rep['development']['counts']['C2']['paired_success'],11)
        self.assertEqual(rep['tests']['H1']['N_only'],1)
        self.assertEqual(rep['tests']['H1']['C2_only'],2)
        self.assertEqual(rep['tests']['H2']['net_lost'],1)
        self.assertEqual(rep['holdout']['counts']['N']['correct_without_accepted_citation'],1)

    def test_crash(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'work'
            def crash(*args):
                raise RuntimeError('fixture')
            with self.assertRaises(RuntimeError):
                runner.phase(out,self.study,False,crash)
            self.assertTrue((out/'pending.json').is_file())
            with self.assertRaisesRegex(ValueError, 'uncertain'):
                runner.phase(out,self.study,False,canned)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            bank,pins,out,key,salt,scored,c3=[root/x for x in ('bank','pins','run','key','salt','scored','c3')]
            bank.write_bytes(self.data)
            opts=['--bank',bank,'--pins',pins]
            invoke(runner.main,'prepare',*opts,'--dev-seed',101,'--protocol-seed',102,
                   '--commitment',self.study[1]['commitment'])
            self.assertEqual(pins.read_bytes(),v.wire(self.study[1]))
            with self.assertRaises(ValueError):
                invoke(runner.main,'check',*opts,'--pins-sha','0'*64)
            opts+=['--pins-sha',sha(pins)]
            invoke(runner.main,'check',*opts)
            run=[*opts,'--model-dir',root,'--phase-approved','--out',out]
            raw,prefix=out/'raw.jsonl',out/'prefix.sha256'
            with patch.object(runner,'runtime',return_value=None), patch.object(
                    runner,'infer',side_effect=lambda _,prompt,seed:canned(prompt,seed)) as stub:
                invoke(runner.main,'dev',*run)
                dev=sha(raw)
                self.assertEqual(stub.call_count,48)
                self.assertFalse((out/'schedule.jsonl').exists())
                invoke(v.main,'dev',*opts,'--out',out,'--raw-sha',dev,'--prefix-sha',sha(prefix))
                with self.assertRaises(ValueError):
                    invoke(runner.main,'holdout',*run,'--confirm-settings','--dev-raw-sha','0'*64)
                for _ in range(2):
                    invoke(runner.main,'holdout',*run,'--confirm-settings','--dev-raw-sha',dev)
                self.assertEqual(stub.call_count,432)
            audit=[*opts,'--raw-sha',sha(raw),'--prefix-sha',sha(prefix),'--dev-raw-sha',dev]
            invoke(v.main,'full',*audit,'--out',out,'--c3',c3)
            self.assertEqual(len(c3.read_bytes().splitlines()),432)
            score=[*audit,'--run',out,'--key',key,'--salt',salt,'--out',scored,'--key-released']
            with self.assertRaisesRegex(ValueError,'external digest'):
                invoke(a.main,*[x if x != sha(raw) else '0'*64 for x in score])
            self.assertFalse(scored.exists())
            key.write_bytes(v.wire(self.key))
            salt.write_bytes(b'wrong salt')
            with self.assertRaisesRegex(ValueError,'commitment'):
                invoke(a.main,*score)
            salt.write_bytes(SALT)
            invoke(a.main,*score)
            self.assertEqual(c3.read_bytes(),(scored/'c3.jsonl').read_bytes())
            rep=json.loads((scored/'report.json').read_bytes())
            self.assertEqual(rep['holdout']['counts']['N']['paired_success'],96)
            self.assertEqual(rep['tests']['H1']['p_two_sided'],1)
            self.assertFalse(rep['tests']['PASS'])
            with self.assertRaisesRegex(ValueError,'new output'):
                invoke(a.main,*score)
            for path in [raw,prefix,out/'schedule.jsonl',bank,out/'dev-receipt.json',out/'commits'/'137']:
                old=path.read_bytes()
                path.write_bytes(old+b' ')
                with self.assertRaises(ValueError):
                    invoke(v.main,'full',*audit,'--out',out)
                path.write_bytes(old)
        self.assertNotIn('llama_cpp',sys.modules)


if __name__ == '__main__':
    unittest.main(verbosity=2)
