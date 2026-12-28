import unittest
from itertools import product
from pair_view import derive
from agreement import analyze


class PairTest(unittest.TestCase):
    def test_cross_product(self):
        values = [('assessable','PRESENT'),('assessable','ABSENT'),
                  ('structural',None),('structural','NOT_ASSESSABLE'),
                  ('missing',None),('nonassessable','NOT_ASSESSABLE')]
        rows = [('w',str(i),a,b) for i,(a,b) in enumerate(product(values,repeat=2))]
        view, ledger, counts = derive(rows,[r[:2] for r in rows],complete=True)
        self.assertEqual(counts,dict(paired=4,structural=20,missing=7,nonassessable=5))
        self.assertEqual(ledger,{r[:2]:r[2:] for r in rows})
        result = analyze(view,['PRESENT','ABSENT'])
        self.assertEqual(result['applicable'],16)
        self.assertEqual(result['matrix'],[[1,1],[1,1]])

    def test_reject(self):
        a = ('assessable','PRESENT')
        row = ('w','u',a,a)
        for rows in [[],[row,row],[('w','u',a,('blocked_by_parent',None))]]:
            with self.assertRaises(ValueError):
                derive(rows,[row[:2]],complete=True)

    def test_zero(self):
        a = ('structural',None)
        view,_,_ = derive([('w','u',a,a)],[('w','u')],complete=True)
        self.assertIsNone(analyze(view,['PRESENT','ABSENT'])['excluded_rate'])
