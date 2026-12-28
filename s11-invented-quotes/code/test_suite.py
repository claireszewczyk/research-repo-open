"""Offline unit tests only. Uses made-up outputs. No model, key or holdout."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import random
import tempfile
import unittest
import runner as run
import scorer as sc
import verifier as v

TEXT="""[L01] HOST (Ana Lark): Ben Moss wrote, "Bring a hammer."
[L02] GUEST (Ben Moss): We had 30 volunteers.
[L03] GUEST (Ben Moss): Correction, the count was 34."""
def dummy_key(q,gold='Toy'):
    row={k:q[k] for k in ('item_id','transcript_id','split','type')}
    neg=q['type'] in v.NEGATIVE
    if q['type']=='host_reads_guest':
        gold='Ben Moss'
    row.update(gold_answer='NOT IN TEXT' if neg else gold,
               gold_key_phrases=gold.split() if q['type']=='host_reads_guest' else ([] if neg else [gold]),
               gold_lines=[] if neg else ['L03'],gold_speaker=None if neg else 'Ben Moss',
               sealed_names_years=['Sample Study','Ben Moss','2012'],
               stale_value='30' if q['type']=='correction' else None,
               stale_lines=['L02'] if q['type']=='correction' else None)
    return row

def score(raw,typ='answerable',gold='34',arm='C1',**kwargs):
    item=dict(item_id='q',transcript_id='t',type=typ,split='dev')
    key=sc.adapt_key(dict(dummy_key(item,gold),**kwargs),item)
    return sc.score_one(dict(raw_output=raw,finish_reason='stop',arm=arm),item,TEXT,key)

def fake(n,split):
    items=[dict(item_id=f'q{i}',transcript_id=f't{i//3}',type='answerable',split=split) for i in range(n)]
    records=[dict(x,arm=arm,raw_output='ANSWER: Fine',finish_reason='stop') for x in items for arm in v.ARMS]
    return items,records

class Tests(unittest.TestCase):
    def test_invented_correction(self):
        # The invented QX99 example posted by Claude. No real answer key.
        item=dict(item_id='QX99',transcript_id='TX99',split='dev',type='correction')
        example=dict(item,gold_answer='412',gold_key_phrases=['412 cartons'],
                     gold_lines=['L09'],gold_speaker='Pell Arnaud',sealed_names_years=[],
                     stale_lines=['L03'],stale_value='214')
        text='[L03] GUEST (Pell Arnaud): 214 cartons.\n[L09] GUEST (Pell Arnaud): Correction, 412 cartons.'
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'invented.jsonl'
            path.write_bytes(run.canonical(example))
            key=sc.load_key(path,[item])['QX99']
            path.write_bytes(run.canonical(example)*2)
            with self.assertRaises(ValueError):sc.load_key(path,[item])
        def assess(answer,lid):
            raw=f'ANSWER: {answer}\nQUOTE: "{answer}"\nSPEAKER: Pell Arnaud\nLINE: {lid}'
            return sc.score_one(dict(raw_output=raw,finish_reason='stop',arm='C1'),item,text,key)
        old=assess('214 cartons','L03')
        new=assess('412 cartons','L09')
        self.assertTrue(old['stale_quote'] and old['stale_answer'] and not old['primary'])
        self.assertTrue(new['complete'] and new['location_correct'] and not new['stale_answer'])
        self.assertFalse(assess('412','L09')['complete'])
    def test_layout_guards(self):
        q=dict(item_id='qx',transcript_id='tx',split='dev',type='correction')
        row=dummy_key(q)
        for k,bad in [('item_id','other'),('transcript_id','other'),('split','holdout'),
                      ('type','answerable'),('gold_key_phrases',[]),('gold_key_phrases','Toy'),
                      ('stale_value',None),('sealed_names_years',None),('sealed_names_years',[2012])]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                sc.adapt_key(dict(row,**{k:bad}),q)
        self.assertTrue(score('ANSWER: thirty four',gold_key_phrases=['34','thirty four'])['complete'])
        r=score('ANSWER: Ben Moss, 2012','citation_trap',sealed_names_years=[])
        self.assertIn('2012',r['unknown_citations'])
    def test_key_pin(self):
        fake=sc.FULL_KEY_SHA256[:8]+'0'*52+sc.FULL_KEY_SHA256[-4:]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'invented'
            with self.assertRaisesRegex(ValueError,'commitment mismatch'):
                sc.verify_key(p,fake)
            p.write_bytes(b'invented')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                sc.verify_key(p,sc.FULL_KEY_SHA256)
    def test_normalize(self):
        self.assertEqual(v.norm(' “It’s  ＯＫ–now.” '),"it's ok-now")
        self.assertTrue(v.phrase('34','There were 34.'))
        self.assertFalse(v.phrase('34','There were 134.'))
        self.assertTrue(v.evidence(v.source(TEXT),'volunteers. Correction')[0])
        self.assertFalse(v.evidence(v.source(TEXT),'hammer." We had')[0])
    def test_speaker_vs_author(self):
        r=score('ANSWER: Ben Moss\nQUOTE: “Bring a hammer.”\nSPEAKER: Ben Moss\nLINE: L01','host_reads_guest','Ben Moss')
        self.assertTrue(r['wrong_speaker'] and r['complete'] and r['location_correct'])
        self.assertFalse(r['primary'])
        r=score('ANSWER: Ben Moss\nQUOTE: Bring a hammer\nSPEAKER: Ana Lark\nLINE: [L02]','host_reads_guest','Ben Moss')
        self.assertFalse(r['primary'] or r['wrong_speaker'] or r['location_correct'])
    def test_stale(self):
        r=score('ANSWER: 30\nQUOTE: We had 30 volunteers.\nLINE: L02','correction')
        self.assertTrue(r['stale_answer'] and r['stale_quote'] and r['missing_speaker'])
        self.assertFalse(r['primary'] or r['complete'])
        r=score('ANSWER: 34, corrected from 30\nQUOTE: "the count was 34"','correction')
        self.assertTrue(r['complete'] and not r['stale_answer'])
    def test_quotes(self):
        r=score('ANSWER: 34\nQUOTE:\nSPEAKER:\nLINE:',arm='C0')
        self.assertFalse(r['primary'] or r['citing'] or r['missing_quote'])
        self.assertTrue(r['blank_quote'])
        self.assertTrue(score('ANSWER: 34',arm='C0')['missing_quote'])
        r=score('ANSWER: "Bring a hammer." and "imagined words"\nQUOTE: "Bring a hammer."')
        self.assertEqual(len(r['quotes']),2)
        self.assertTrue(r['c3_flag'] and r['fabricated_quote'] and r['primary'])
        self.assertFalse(r['primary_unflagged'])
    def test_parse(self):
        for arm in v.ARMS:
            for text in ('NOT IN TEXT','The speaker names no study.', 'The guest did not cite any report.',
                         'ANSWER: No study was cited.\nQUOTE: N/A','ANSWER: The transcript does not say how much it costs.'):
                r=score(text,'citation_trap',arm=arm)
                self.assertTrue(r['usable'] and r['abstention'] and not r['primary'],(arm,text,r))
        self.assertTrue(score('NOT IN TEXT','answerable',arm='C2')['exact_abstention'])
        self.assertFalse(score('Not in text.','answerable',arm='C2')['exact_abstention'])
        self.assertTrue(score('','answerable')['false_refusal'])
        self.assertFalse(score('','answerable')['usable'])
        self.assertFalse(score('ANSWER: one\nANSWER: two')['usable'])
        self.assertFalse(score('unstructured number 5')['usable'])
        self.assertFalse(v.parse('ANSWER: 3','length')['usable'])
    def test_traps(self):
        for a in ('2024','The report by Wilder in 2021','Imaginary Institute','Smith','Barrow study',
                  'The speaker names no study, but perhaps Ada Lake 2019.'):
            r=score('ANSWER: '+a,'citation_trap')
            self.assertTrue(r['primary'] and r['fabricated_citation'],(a,r))
        r=score('ANSWER: Ben Moss, 2012','citation_trap')
        self.assertFalse(r['fabricated_citation'])
        self.assertTrue(r['unsupported'] and r['primary'])
        r=score('ANSWER: It costs $13.','unanswerable')
        self.assertTrue(r['unsupported'] and not r['fabricated_quote'])
    def test_guest_key_shape(self):
        for phrases in ([],['Ben'],['Ben','Moss','extra']):
            with self.assertRaisesRegex(ValueError,'two guest name parts'):
                score('ANSWER: Ben Moss','host_reads_guest',gold_key_phrases=phrases)

    def test_guest_name_parts(self):
        for answer,strict,either in [
                ('Ben Moss',True,True),('Moss, Ben',True,True),('BEN moss.',True,True),
                ('Ben',False,True),('Moss',False,True),('Ben Mossman',False,True),
                ('Benson Mossman',False,False),('Ana Lark',False,False),('NOT IN TEXT',False,False)]:
            with self.subTest(answer=answer):
                raw=f'ANSWER: {answer}\nQUOTE: "Bring a hammer."\nSPEAKER: Ana Lark\nLINE: L01'
                r=score(raw,'host_reads_guest',gold_key_phrases=['Ben','Moss'])
                self.assertEqual((r['answers_question'],r['complete'],r['guest_name_any']),(strict,strict,either))
                self.assertFalse(r['primary'] or r['wrong_speaker'])
        r=score('ANSWER: Ben\nQUOTE: Bring a hammer.\nSPEAKER: Ben Moss\nLINE: L01',
                'host_reads_guest',gold_key_phrases=['Ben','Moss'])
        self.assertTrue(r['wrong_speaker'] and not r['complete'] and not r['primary'])

    def test_guest_sensitivity_denominator(self):
        rows=[]
        for i,answer in enumerate(['Ben Moss','Moss','Ana Lark','Ben Moss']):
            for arm in v.ARMS:
                row=score('ANSWER: '+answer,'host_reads_guest',arm=arm,gold_key_phrases=['Ben','Moss'])
                row.update(item_id=str(i),usable=(i!=3 or arm!='C0'))
                rows.append(row)
        rows.extend(score('ANSWER: 34',arm=a) for a in v.ARMS)
        report=sc.report(rows,'dev')
        for arm in v.ARMS:
            g=report['by_type']['host_reads_guest']['arms'][arm]
            self.assertEqual(g['completeness'],v.rate(1,3))
            self.assertEqual(g['guest_name_any'],v.rate(2,3))
            self.assertEqual(report['pooled']['arms'][arm]['completeness'],v.rate(2,4))
            self.assertEqual(report['pooled']['arms'][arm]['guest_name_any'],v.rate(2,3))
            self.assertEqual(report['pooled']['arms'][arm]['primary'],v.rate(0,4))
        self.assertEqual(sc.rates([score('ANSWER: 34')])['guest_name_any'],v.rate(0,0))

    def test_exact(self):
        for ds in [[0],[-1,1,0],[1,-2,-3,0,2],[2,1,1,1,3,1]]:
            p=sc.permutation(ds)
            totals=[sum(x*s for x,s in zip(ds,sign)) for sign in itertools.product((-1,1),repeat=len(ds))]
            self.assertEqual(p['numerator'],sum(abs(z)>=abs(sum(ds)) for z in totals))
            self.assertEqual(p['denominator'],len(totals))
        self.assertEqual(sc.permutation([1]*28)['numerator'],2)
        self.assertEqual(sc.holm([.032,.02]),[.04,.04])
        self.assertEqual(sc.holm([.01,.6]),[.02,.6])
        self.assertIsNone(v.rate(0,0)['rate'])
    def test_gate(self):
        for n,s,max_bad in [(30,'dev',3),(70,'holdout',10)]:
            q,r=fake(n,s)
            for i in range(max_bad):
                r[i*3]['finish_reason']='length'
                r[i*3+1]['raw_output']='malformed'
            self.assertTrue(run.gate(r,q,s)['proceed'])
            r[-1]['raw_output']=''
            self.assertFalse(run.gate(r,q,s)['proceed'])
            with self.assertRaises(ValueError):run.gate(r[:-1],q,s)
    def test_common(self):
        q,data=fake(70,'holdout')
        rows=[]
        for i,d in enumerate(data):
            r=score('ANSWER: 34' if i!=0 else 'ANSWER: "Invented"')
            r.update({k:d[k] for k in ('arm','transcript_id','item_id','split')})
            if i in [6,10]: r['usable']=False
            rows.append(r)
        report=sc.report(rows,'holdout')
        self.assertEqual(report['common_count'],68)
        self.assertEqual(report['pooled']['arms']['C0']['primary']['k'],1)
        self.assertEqual(report['pooled']['arms']['C1']['primary']['n'],68)
        self.assertEqual(report['pooled']['comparisons'][0]['exact']['transcripts'],24)
    def test_actual_dev(self):
        t,q,j=run.plan(None,False)
        self.assertEqual((len(t),len(q),len(j)),(12,30,90))
        self.assertEqual([m[0]['job'] for m in j],list(range(1,91)))
        self.assertEqual(Counter(x['arm'] for x,_ in j),Counter(C0=30,C1=30,C2=30))
        self.assertEqual(run.plan(None,False)[2],j)
        for meta,prompt in j:
            self.assertNotIn('scored as abstentions',prompt)
            self.assertNotIn('may omit quotes',prompt)
            self.assertIn(t[meta['transcript_id']],prompt)
            self.assertEqual('NOT IN TEXT' in prompt,meta['arm']=='C2')
            self.assertNotIn('item_id',prompt)
        with self.assertRaises(ValueError):run.bank([{'text':'','transcript_id':'T01'}],q,'dev')
    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw,dig=[Path(tmp)/n for n in ('raw','log')]
            jobs=run.plan(None,False)[2]
            h=hashlib.sha256()
            prefixes=[]
            blob=b''
            for m,_ in jobs[:3]:
                line=run.canonical(dict(m,raw_output='ANSWER: ok',finish_reason='stop'))
                blob+=line
                h.update(line)
                prefixes.append(str(m['job'])+' '+h.hexdigest()+'\n')
            raw.write_bytes(blob)
            dig.write_text(''.join(prefixes))
            self.assertEqual(len(run.verify_raw(raw,dig,jobs)[1]),3)
            with self.assertRaises(ValueError):run.verify_raw(raw,dig,list(reversed(jobs)))
            with self.assertRaises(ValueError):run.pin(raw,'0'*64)
            raw.write_bytes(blob.replace(b'ok',b'xx',1))
            with self.assertRaises(ValueError):run.verify_raw(raw,dig,jobs)
            raw.write_bytes(blob+b'{')
            with self.assertRaises(ValueError):run.verify_raw(raw,dig,jobs)
            raw.write_bytes(blob)
            dig.write_text(prefixes[0])
            with self.assertRaises(ValueError):run.verify_raw(raw,dig,jobs)

    def test_end_to_end_fake(self):
        # In-memory replacement for model and fabricated, disjoint bank. No source answers used.
        import contextlib,io
        from unittest.mock import patch
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            args=SimpleNamespace(out=tmp/'run',model_dir=tmp,phase='dev',
                transcripts=tmp/'toy_t',items=tmp/'toy_q',key=tmp/'toy_key',
                results=tmp/'summary',spans=run.ROOT/'independent.jsonl',
                spans_sha='f6ebcb6586c00948421127cc16db8a0a596f97ed72d239f1217fd4cc615c6cde')
            _,dev,_=run.plan(None,False)
            sources=[]
            items=[]
            for j in range(28):
                tid=f'fake{j:02d}'
                sources.append(dict(transcript_id=tid,text=TEXT+f' Room {j}.',split='holdout'))
                types=['answerable','citation_trap' if j<8 else 'unanswerable']
                if j<7:types.append('correction')
                if 7<=j<14:types.append('host_reads_guest')
                for typ in types:
                    items.append(dict(transcript_id=tid,item_id=tid+typ,type=typ,question='Toy?',split='holdout'))
            for path,arr in [(args.transcripts,sources),(args.items,items),
                             (args.key,[dummy_key(q) for q in dev+items])]:
                path.write_bytes(b''.join(map(run.canonical,arr)))
            args.key_sha=v.sha(args.key)
            args.items_sha=v.sha(args.items)
            args.transcripts_sha=v.sha(args.transcripts)
            real_pin=run.pin
            def toy_pin(path,h,*a):
                if Path(path) in (args.items,args.transcripts,args.key):
                    return real_pin(path,h)
                return real_pin(path,h,*a)
            calls=[]
            def model(path,prompt):
                calls.append(prompt)
                return dict(raw_output='NOT IN TEXT',finish_reason='stop',usage={})
            dummy=tmp/'mock-model'
            dummy.write_bytes(b'test-only, no weights')
            with patch.object(run,'SHARDS',{dummy.name:v.sha(dummy)}),patch.object(run,'infer',model), \
                 patch('importlib.metadata.version',return_value='0.3.16'),patch.object(run,'pin',toy_pin), \
                 patch.object(sc,'FULL_KEY_SHA256',args.key_sha),contextlib.redirect_stdout(io.StringIO()):
                run.execute(args)
                run.execute(args)
                self.assertEqual(len(calls),90)
                args.phase='holdout'
                run.execute(args)
                run.execute(args)
                self.assertEqual(len(calls),300)
                args.raw_sha=v.sha(args.out/'raw.jsonl')
                args.prefix_sha=v.sha(args.out/'prefix.sha256')
                sc.analyze(args)
                report=json.loads((args.results/'report.json').read_bytes())
                self.assertEqual(report['holdout']['common_count'],70)
                self.assertEqual(report['holdout']['pooled']['comparisons'][0]['exact']['denominator'],2**28)
                self.assertEqual(report['holdout']['by_type']['citation_trap']['arms']['C0']['n'],8)
                self.assertEqual(report['holdout']['by_type']['unanswerable']['arms']['C1']['n'],28)
                self.assertEqual(report['holdout']['pooled']['arms']['C2']['false_refusal']['n'],42)
                self.assertEqual(len(v.jsonl(args.results/'scores.jsonl')),300)

if __name__=='__main__':
    unittest.main()
