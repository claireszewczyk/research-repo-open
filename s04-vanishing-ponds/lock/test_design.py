from simulation import *
from unittest import TestCase,main
class Design(TestCase):
    def test_graph(self):
        g=adjacency([(0,0),(.25,0),(.5,0),(1,1)],.25)
        self.assertEqual(g,[[1],[0,2],[1],[]])
        self.assertEqual(bridge_scores(g),[0,1,0,0])
        self.assertEqual(list(compare(g,{1},{'restore':[1],'already_wet':[0]})),
                         [('restore',4,3,.75,.75),('already_wet',3,1,.25,1/3)])
    def test_loss(self):
        self.assertEqual(ranked_losses([0,.1,.15],[1,0,0],.2,2),{1,2})
        self.assertEqual(ranked_losses([0,.1,.15],[1,0,0],0,2),{0,1})
    def test_effect(self):
        scores={('cluster','bridge'):5,('cluster','shade'):3,('shuffle','bridge'):6,('shuffle','shade'):2}
        self.assertEqual(contrast(scores),-2)
        self.assertEqual(interval([-2]*4,10),(-2,-2,-2))
if __name__=='__main__':main()
