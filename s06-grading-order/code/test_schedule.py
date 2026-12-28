import unittest,tempfile,pathlib
from grading import *
class Design(unittest.TestCase):
 def test_balance(self):
    jobs=schedule(1,731)
    self.assertEqual(len(set(jobs.values())),48)
    self.assertEqual(set(v[1] for v in jobs.values()),set(ORDERS))
    ratings={j:[ord(i)-65 for i in o] for j,(_,o,r) in jobs.items()}
    self.assertEqual(list(paired(jobs,ratings,{'1':[0,1,2,3]})),[('1',0,0,0)])
 def test_reject(self):
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t)/'toy.csv'
        for s in ['','J,1,,1,1','J,1,1,1,1\nJ,1,1,1,1','K,1,1,1,1','J,nan,1,1,1','J,3,1,1,1']:
            p.write_text('job,p1,p2,p3,p4\n'+s)
            self.assertRaises(ValueError,read,p,'job,p1,p2,p3,p4',{'J'},0,2)
if __name__=='__main__':unittest.main()
