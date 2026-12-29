"""Adversarial synthetic checks. No human ratings or calibration decisions."""
import unittest
from itertools import product
from individual import Rating, reconcile, PARENT, CHILD

RUNS = ('run-a', 'run-b')
READERS = ('left', 'right')
REPORT = 'report_retention'


def project(rows, name, **design):
    return reconcile(RUNS, [(w, 'p') for w in RUNS], READERS,
                     list(product(RUNS, READERS)), rows, name,
                     complete=True, draws=40, **design)


class DesignTests(unittest.TestCase):
    def test_omission_fails_closed(self):
        for construct in (REPORT, CHILD, PARENT):
            with self.assertRaises(TypeError):
                project([], construct)

    def test_invalid_declarations(self):
        for invalid in (None, '', 'run-a', ['other'], ['run-b'] * 2):
            with self.assertRaises(ValueError):
                project([], REPORT, no_report=invalid)

    def test_design_exclusion_vs_missing_report(self):
        rows = [Rating(w, 'p', PARENT, r, r, 'PRESENT')
                for w, r in product(RUNS, READERS)]
        for name, label in [(REPORT, 'FULL'), (CHILD, 'PRESENT')]:
            data = rows + [Rating('run-a', 'p', name, r, r + '-report', label)
                           for r in READERS]
            for absent, e, rate in [(['run-b'], 1, 0), ([], 2, .5)]:
                value = project(data, name, no_report=absent)
                self.assertEqual(value['applicable_denominator'], e)
                self.assertEqual(value['analysis_denominator'], 1)
                self.assertEqual(value['analysis']['excluded_rate'], rate)

    def test_local_keys_and_parents_round_trip(self):
        rows = [Rating(w, 'p', c, r, r + c, 'PRESENT')
                for w, r, c in product(RUNS, READERS, (PARENT, CHILD))]
        result = project(rows, CHILD, no_report=[])
        self.assertEqual(result['analysis_denominator'], 2)
        keys = {(unit['run_id'], cell[field]) for unit in result['ledger']
                for cell in unit['readers'] for field in ('parent_id', 'annotation_id')}
        self.assertEqual(keys, {(x.workshop, x.annotation_id) for x in rows})

    def test_reader_missingness_is_not_pair_exclusion(self):
        units = [('run-a', str(i)) for i in range(40)]
        rows = [Rating(w, u, PARENT, r, r + u, 'PRESENT')
                for w, u in units for j, r in enumerate(READERS)
                if int(u) // 3 != j]
        d = reconcile(RUNS[:1], units, READERS, [('run-a', r) for r in READERS],
                      rows, PARENT, complete=True, no_report=(), draws=40)
        self.assertEqual(d['analysis_denominator'], 34)
        self.assertAlmostEqual(d['analysis']['excluded_rate'], .15)
        for r in READERS:
            self.assertEqual(d['reader_states'][r]['missing'] / 40, .075)
