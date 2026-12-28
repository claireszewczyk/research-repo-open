import unittest
from fractions import Fraction
from metric import contrast, exclusive, tokens


class MetricTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(tokens("ＴＨＥ café CAFÉ! x_y 7 44 blue-green dog's"),
                         {'café','44','blue','green','dog'})

    def test_exclusions(self):
        self.assertEqual(exclusive('rain', ['rain sky cloud sun','sky snow ice','cloud','snow']),
                         [{'sun'},{'ice'},set(),set()])

    def test_distinct_and_swap(self):
        replies = ['maple maple cedar oak', 'pine fir', 'spruce']
        follow = 'maple MAPLE fir'
        self.assertEqual(contrast('',replies,0,1,follow), Fraction(-1,6))
        self.assertEqual(contrast('',replies,1,0,follow), Fraction(1,6))

    def test_no_stemming_or_positive_filter(self):
        self.assertEqual(contrast('', ['leaf','root'],0,1,'leaves roots'),0)
        self.assertEqual(contrast('', ['leaf','root'],0,1,'the'),0)

    def test_empty(self):
        for f in (' EMPTY STRING ', '  '):
            self.assertIsNone(contrast('', ['leaf','root'],0,1,f))
        for opener in ('leaf','root'):
            self.assertIsNone(contrast(opener,['leaf','root'],0,1,'root'))

    def test_bad_pair(self):
        with self.assertRaises(ValueError):
            contrast('', ['leaf','root'],0,0,'leaf')
