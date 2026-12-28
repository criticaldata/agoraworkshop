import unittest
from fractions import Fraction
from opportunity import conditional_reference


class OpportunityTests(unittest.TestCase):
    turns = list(enumerate('ABAC'))
    pool = {0: [], 1: [0], 2: [1], 3: [0, 1, 2]}

    def check(self, links=(), pool=None, complete=True):
        return conditional_reference(self.turns, links, self.pool if pool is None else pool,
                                     complete=complete)

    def test_two_draws(self):
        r = self.check([(3, 0), (3, 2)])
        self.assertEqual(r['distribution'], {(2, 0, 0): Fraction(1, 3),
                                              (1, 1, 0): Fraction(2, 3)})
        self.assertEqual(r['raw'], 1)

    def test_multiple_turns(self):
        r = self.check([(1, 0), (3, 1), (3, 1)])
        self.assertEqual(r['distribution'][(2, 0, 0)], Fraction(2, 3))
        self.assertEqual(r['raw'], .25)
        self.assertEqual(r['exposure'], dict(A=3, B=2, C=0))

    def test_incomplete(self):
        self.assertIsNone(self.check(complete=False))

    def test_zero(self):
        self.assertIsNone(self.check()['raw'])

    def test_hidden(self):
        with self.assertRaises(ValueError):
            self.check([(3, 2)], dict(self.pool) | {3: [0]})

    def test_bad_map(self):
        for invalid in [{}, {2: [0]}, {1: [2]}, {3: [1, 1]}]:
            with self.assertRaises(ValueError):
                self.check(pool=self.pool | invalid if invalid else {})
