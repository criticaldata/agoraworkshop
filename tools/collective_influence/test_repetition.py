"""Exact synthetic reference for duplicated recipient draws. No workshop data."""
import unittest
from math import sqrt
from concentration import exact, indices


def moments(n, block):
    """Uniform iid recipients, each repeated the same number of times."""
    if n < 2 or block < 1 or n % block:
        raise ValueError("Require complete blocks and at least two edges")
    mean = mse = adjusted = 0.0
    for prob, (raw, _) in exact(n // block, [1/3]*3):
        # Repeating all counts preserves proportions.
        mean += prob * raw
        mse += prob * raw**2
        adjusted += prob * (n*raw - 1)/(n-1)
    return mean, sqrt(mse), adjusted


class Repetition(unittest.TestCase):
    def test_reference(self):
        for block, expected in [(1, (.1, sqrt(.019), 0)),
                                (2, (.2, sqrt(.072), 1/9))]:
            for observed, target in zip(moments(10, block), expected):
                self.assertAlmostEqual(observed, target)

    def test_duplicate_invariance(self):
        self.assertEqual(indices([2,2,1])[0], indices([4,4,2])[0])
        self.assertNotEqual(indices([2,2,1])[1], indices([4,4,2])[1])

    def test_partial_block(self):
        with self.assertRaises(ValueError):
            moments(9, 2)
