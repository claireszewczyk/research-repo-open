"""Regression checks for score.py. Evaluates invented counts, with no external inputs."""
from pathlib import Path
import subprocess,sys,io,csv,unittest
ROOT=Path(__file__).resolve().parent

def invoke(mode,src):
    return subprocess.run([sys.executable,'-I','-B',str(ROOT/'score.py'),mode,str(src)],capture_output=True,text=True)

def load(mode):
    res=invoke(mode,ROOT/('example-'+mode+'.csv'))
    if res.returncode: raise ValueError(res.stderr)
    return list(csv.DictReader(io.StringIO(res.stdout)))

class Check(unittest.TestCase):
    def test_counts(self):
        a,b,c,d=load('counts')
        self.assertEqual(a['corrected_pct'],'10.0000')
        self.assertEqual(a['first_pct'],'80.0000')
        self.assertEqual(a['completion_pct'],'90.0000')
        self.assertEqual(c['completion_pct'],'100.0000')
        self.assertEqual(c['delta_ms'],'0.0000')
        self.assertEqual((b['completion_pct'],b['completion_ceiling_pct']),('80.0000','90.0000'))
        self.assertEqual((b['actions_per_record'],b['ms_per_record']),('3.0000','2500.0000'))
        self.assertEqual((d['missing_pct'],d['completion_ceiling_pct']),('100.0000','100.0000'))
        self.assertEqual((d['ms_per_record'],d['actions_per_record']),('',''))
        self.assertTrue(all(b[k]==d[k]=='' for k in ['delta_ms','delta_completion_pp','delta_first_pp']))
    def test_assumptions(self):
        a,b=load('assumptions')
        # Of 100 equally weighted two-action cases, 81 have no slip.
        # Half of the 19 remaining cases succeed after the recovery step.
        self.assertEqual((b['first_pct'],b['completion_pct'],b['unfinished_pct']),('81.0000','90.5000','9.5000'))
        self.assertEqual((b['delta_first_pp'],b['delta_completion_pp']),('-19.0000','-9.5000'))
        self.assertEqual((b['expected_actions'],b['expected_ms'],b['delta_ms']),('2.1900','1314.0000','314.0000'))
    def test_pilot_costs(self):
        from decimal import Decimal as D
        with (ROOT/'pilot-usability.csv').open(newline='') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),6)
        base=rows[0]
        self.assertEqual(base['design'],'None')
        for row in rows:
            for raw,delta in [('taps','extra_taps'),('estimated_seconds','extra_seconds'),('estimated_errors_pct','error_delta_pp')]:
                self.assertEqual(D(row[delta])+D(base[raw]),D(row[raw]))
            self.assertLessEqual(abs(D(row['time_ratio'])*D(base['estimated_seconds'])-D(row['estimated_seconds'])),D('0.0005')*D(base['estimated_seconds']))
    def test_reject(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'invalid.csv'
            for mode in ('counts','assumptions'):
                header,example,*rest=(ROOT/('example-'+mode+'.csv')).read_text().splitlines()
                bad=[example+','+'extra',example+'\n'+example,example.replace('baseline','=formula'),example.replace('baseline','')]
                if mode=='counts':
                    bad.extend([example.replace(',10,',',11,'),example.replace(',2,22,',',0,22,'),example.replace(',2,22,',',5,22,'),example.replace(',22,',',,'),example.replace(',22,',',-1,'),'a,b,c,0,0,0,0,0,0,0,,'])
                else:
                    bad.extend([example.replace(',2,',',0,'),example.replace(',500,0,',',500,101,')])
                for item in bad:
                    p.write_text(header+'\n'+item+'\n')
                    result=invoke(mode,p)
                    self.assertNotEqual(result.returncode,0,item)
                    self.assertEqual(result.stdout,'')
if __name__=='__main__':unittest.main()
