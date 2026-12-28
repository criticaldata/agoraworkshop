"""Exact fixed-peer stress test with three initiators and self-links excluded."""
import unittest
from itertools import product
from statistics import mean
from concentration import indices


def assignments(weights):
    for targets in product((1, 2), (0, 2), (0, 1)):
        counts = [0, 0, 0]
        for target, weight in zip(targets, weights):
            counts[target] += weight
        yield indices(counts)[0]


class FixedPeer(unittest.TestCase):
    def test_balanced_repetition(self):
        for repeats in range(1, 21):
            values = list(assignments([repeats]*3))
            self.assertEqual(values.count(0), 2)
            self.assertEqual(values.count(1/3), 6)
            self.assertAlmostEqual(mean(values), .25)

    def test_unequal_activity(self):
        self.assertAlmostEqual(mean(assignments([4, 3, 3])), .2575)
        self.assertAlmostEqual(mean(assignments([9, 8, 8])), .2512)


    def test_bias_relative_to_expected_shares(self):
        for weights, bias in [([4, 3, 3], .255), ([9, 8, 8], .2508)]:
            # Expected shares are proportional to the other initiators' weights.
            target = indices([sum(weights)-w for w in weights])[0]
            self.assertAlmostEqual(mean(assignments(weights))-target, bias)
