import unittest
from concentration import indices, inventory, exact


class Test(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(indices([0]*3), (None,None))

    def test_single(self):
        self.assertEqual(indices([0,1,0]), (1,None))

    def test_negative(self):
        self.assertEqual(indices([1]*3), (0,-.5))

    def test_permutation(self):
        self.assertEqual(indices([2,2,6]),indices([6,2,2]))

    def test_weights(self):
        for x in [[1.2,2],[-1,2],[1]]:
            with self.assertRaises(ValueError):
                indices(x)

    def test_pairs(self):
        turns = list(enumerate('ABCA'))
        self.assertEqual(inventory(turns,[(2,0)]*2,complete=True),
                         (dict(A=2,B=2,C=1),dict(A=1,B=0,C=0)))
        self.assertIsNone(inventory(turns,[],complete=False))
        for pair in [(3,0),(0,1),(5,0)]:
            with self.assertRaises(ValueError):
                inventory(turns,[pair],complete=True)

    def test_expectations(self):
        for n in range(1,61):
            for p,c in [([1/3]*3,0),([.6,.2,.2],.16),([.8,.1,.1],.49)]:
                cases=list(exact(n,p))
                self.assertAlmostEqual(sum(w for w,_ in cases),1)
                self.assertAlmostEqual(sum(w*x for w,(x,y) in cases),c+(1-c)/n)
                if n>1:
                    self.assertAlmostEqual(sum(w*y for w,(x,y) in cases),c)
