"""Synthetic-only oracle. No files, submitted ratings or other scorer imports."""
from collections import Counter
from itertools import combinations, product
import unittest

from individual import PARENT, Rating, reconcile


class MissingnessMasks(unittest.TestCase):
    def test_all_ordered_two_of_seven(self):
        units = tuple(map(str, range(7)))
        readers = ("a", "b")
        masks = list(map(frozenset, combinations(units, 2)))
        partition = Counter()
        for left, right in product(masks, repeat=2):
            # The reference uses sets only, never the adapter's ledgers.
            excluded = left | right
            complete = set(units) - excluded
            partition[len(left & right)] += 1
            with self.subTest(a=sorted(left), b=sorted(right)):
                ratings = [
                    Rating("w", u, PARENT, r, r + u, "PRESENT")
                    for r, mask in zip(readers, (left, right))
                    for u in units if u not in mask
                ]
                d = reconcile(["w"], [("w", u) for u in units], readers,
                              [("w", r) for r in readers], ratings, PARENT,
                              complete=True, no_report=[])
                self.assertEqual(d["applicable_denominator"], 7)
                self.assertEqual(d["analysis_denominator"], len(complete))
                self.assertEqual(d["pair_states"]["missing"], len(excluded))
                self.assertEqual({row["unit"] for row in d["ledger"]
                                  if row["status"] == "paired"}, complete)
                self.assertAlmostEqual(d["analysis"]["excluded_rate"], len(excluded) / 7)
                for r in readers:
                    self.assertEqual(d["reader_states"][r]["missing"], 2)
                    self.assertEqual(d["reader_states"][r]["assessable"], 5)
        self.assertEqual(partition, {0: 210, 1: 210, 2: 21})
