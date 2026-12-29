"""Synthetic units only. No archive reader, release path or eligibility scoring."""
import unittest
from fractions import Fraction
from itertools import product
from random import Random

from individual import Rating, reconcile

D = 'public_dissent'
P = 'dissent_preservation'
R = 'report_retention'
Y, N, X = 'PRESENT', 'ABSENT', 'NOT_ASSESSABLE'
A, B = 'toy-a', 'toy-b'
W, U = 'toy-workshop', 'toy-unit'


def row(reader, label, construct=D, w=W, u=U, **kwargs):
    return Rating(w, u, construct, reader, f'{w}-{reader}-{construct}-{u}', label, **kwargs)


def run(rows=(), units=((W, U),), workshops=(W,), construct=D, submissions=None, **kw):
    if submissions is None:
        submissions = list(product(workshops, (A, B)))
    kw.setdefault("no_report", ())
    return reconcile(workshops, units, (A, B), submissions, rows, construct,
                     complete=True, draws=40, **kw)


class IndividualTest(unittest.TestCase):
    def check_pair(self, left, right, state, matrix):
        data = run([row(r, v) for r, v in [(A, left), (B, right)] if v])
        result = data['analysis']
        expected = int(state == 'paired')
        self.assertEqual(data['original_units'], 1)
        self.assertEqual(data['original_slots'], 2)
        self.assertEqual(data['pair_states'], {state: 1})
        self.assertEqual(data['analysis_denominator'], expected)
        self.assertEqual(result['applicable'], 1)
        self.assertEqual(result['excluded_rate'], 1 - expected)
        self.assertEqual(result['matrix'], matrix)
        self.assertEqual(data['ledger'][0]['pairwise_assessable'], bool(expected))
        for side, label in zip(data['ledger'][0]['readers'], (left, right)):
            self.assertEqual(side['label'], label)
            self.assertEqual(side['available'], label is not None)
        if not expected:
            self.assertEqual(data['view'][0][2:4], (None, None))
            self.assertEqual(result['estimates'], dict(alpha=None, agreement=None, ac1=None))
        return data

    def test_01_agree(self):
        d = self.check_pair(Y, Y, 'paired', [[1, 0], [0, 0]])
        self.assertEqual(d['analysis']['estimates']['agreement'], 1)

    def test_02_disagree(self):
        d = self.check_pair(Y, N, 'paired', [[0, 1], [0, 0]])
        self.assertEqual(d['analysis']['estimates']['agreement'], 0)

    def test_03_dissent_dispute_is_not_structural(self):
        rows = [row(A, Y), row(B, N), row(A, Y, P)]
        d = run(rows, construct=P)
        self.assertEqual(d['pair_states'], {'disputed': 1})
        self.assertIsNone(d['analysis_denominator'])
        self.assertIsNone(d['view'])
        self.assertEqual(run(rows)['analysis']['paired'], 1)

    def test_04_reader_specific_placeholder(self):
        d = run([row(A, N), row(B, Y), row(A, X, P), row(B, X, P)], construct=P)
        a, b = d['ledger'][0]['readers']
        self.assertEqual([a['applicable'], b['applicable']], [False, True])
        self.assertEqual([a['state'], b['state']], ['structural', 'nonassessable'])
        self.assertEqual(a['label'], b['label'])
        self.assertIsNone(d['analysis'])

    def test_05_missing(self):
        self.check_pair(Y, None, 'missing', [[0, 0], [0, 0]])

    def test_06_both_missing(self):
        self.check_pair(None, None, 'missing', [[0, 0], [0, 0]])

    def test_07_nonassessable(self):
        self.check_pair(X, N, 'nonassessable', [[0, 0], [0, 0]])

    def test_08_both_nonassessable(self):
        self.check_pair(X, X, 'nonassessable', [[0, 0], [0, 0]])

    def test_09_structural(self):
        d = run([row(A, N), row(B, N), row(B, X, P)], construct=P)
        self.assertEqual(d['pair_states'], {'structural': 1})
        self.assertEqual(d['analysis']['applicable'], 0)
        self.assertIsNone(d['analysis']['excluded_rate'])
        self.assertEqual(run(construct=R, no_report=[W])['pair_states'], {'structural': 1})

    def test_10_empty_workshop(self):
        d = run(units=[])
        self.assertEqual(d['workshops'][W], {'units': 0, 'pairs': 0})
        self.assertEqual(d['analysis']['clusters'], 0)

    def test_11_no_pairs(self):
        d = run([row(A, X)])
        self.assertEqual(d['workshops'][W], {'units': 1, 'pairs': 0})
        self.assertEqual(d['analysis']['clusters'], 0)
        self.assertEqual(d['ledger'][0]['reasons'], ['nonassessable', 'missing'])

    def test_12_constant(self):
        r = run([row(A, N), row(B, N)])['analysis']
        self.assertEqual(r['estimates'], dict(agreement=1, ac1=1, alpha=None))

    def test_13_rare(self):
        rows = [row(r, Y if i < n else N, u=str(i))
                for i in range(30) for r, n in [(A, 2), (B, 1)]]
        d = run(rows, [(W, str(i)) for i in range(30)])['analysis']
        self.assertEqual(d['matrix'], [[1, 1], [0, 28]])
        self.assertAlmostEqual(d['estimates']['alpha'], 1-59/171, delta=1e-12)
        self.assertAlmostEqual(d['estimates']['ac1'], 1-1/30/.905, delta=1e-12)

    def test_14_undefined(self):
        r = run([row(A, Y)])['analysis']
        self.assertIsNone(r['estimates']['alpha'])
        self.assertEqual(r['exploratory_ci95'], {})

    def test_15_duplicate(self):
        for rows in ([row(A, Y)]*2, [row(A, Y), row(A, N)]):
            with self.assertRaises(ValueError):
                run(rows)

    def test_16_conflicting_keys(self):
        for r in (row(A, Y, u='unknown'), row(A, Y, w='other'),
                  row('third', Y), row(A, 'FULL')):
            with self.assertRaises(ValueError):
                run([r])
        with self.assertRaises(ValueError):
            run([row(A, Y), Rating(W, 'u2', D, B, row(A, Y).annotation_id, N)],
                [(W, U), (W, 'u2')])

    def test_17_partial(self):
        d = run([row(A, Y), row(B, N), row(A, N, u='u2')], [(W, U), (W, 'u2')])
        self.assertEqual(d['pair_states'], {'paired': 1, 'missing': 1})
        self.assertEqual(d['reader_states'][B], {'assessable': 1, 'missing': 1})
        self.assertEqual(d['analysis']['excluded_rate'], .5)

    def test_18_unequal_workshops(self):
        units = [('a', str(i)) for i in range(4)] + [('b', '0')]
        rows = [row(r, N if w == 'b' and r == B else Y, w=w, u=u)
                for w, u in units for r in (A, B)]
        d = run(rows, units, ['a', 'b', 'empty'])
        self.assertEqual(d, run(rows[::-1], units[::-1], ['b', 'a', 'empty']))
        self.assertEqual(d['analysis']['clusters'], 2)
        self.assertEqual(d['analysis']['estimates']['agreement'], .8)
        self.assertEqual(d['analysis']['leave_one_out']['a']['agreement'], 0)
        self.assertEqual(d['analysis']['leave_one_out']['b']['agreement'], 1)

    def test_19_adjudication_never_replaces_originals(self):
        with self.assertRaises(ValueError):
            run([row(A, N), row(B, Y, stage='adjudicated')])

    def test_20_absent_submission(self):
        d = run([row(A, N)], submissions=[(W, A)])
        self.assertEqual(d['missing_submissions'], [(W, B)])
        self.assertFalse(d['ledger'][0]['readers'][1]['submitted'])
        self.assertEqual(d['pair_states'], {'missing': 1})
        with self.assertRaises(ValueError):
            run([row(B, N)], submissions=[])

    def test_21_unresolved_parent_blocks_entire_view(self):
        for parent in ([], [row(B, X)], [row(B, X), row(B, X, P)]):
            rows = [row(A, Y), row(A, Y, P), *parent]
            rows.extend(row(r, Y, k, u='u2') for r in (A, B) for k in (D, P))
            d = run(rows, [(W, U), (W, 'u2')], construct=P)
            self.assertEqual(d['pair_states'], {'blocked_by_parent': 1, 'paired': 1})
            self.assertEqual(d['candidate_pairs'], 1)
            self.assertIsNone(d['applicable_denominator'])
            self.assertIsNone(d['analysis'])

    def test_22_no_inferred_eligibility(self):
        for rows in ([row(A, X, P)], [row(A, N), row(A, Y, P)],
                     [row(A, N), row(A, X, P, evidence_count=1)]):
            with self.assertRaises(ValueError):
                run(rows, construct=P)
        with self.assertRaises(ValueError):
            reconcile([W], [], [A, B], [], [], P, complete=False, no_report=())

    def test_23_no_report_vs_no_return(self):
        self.assertEqual(run(no_report=[W])['analysis']['applicable'], 1)
        self.assertEqual(run(construct=R)['analysis']['applicable'], 1)
        with self.assertRaises(ValueError):
            run([row(A, 'FULL', R)], construct=R, no_report=[W])

    def test_24_reader_orientation_and_retention(self):
        d = run([row(A, 'FULL', R), row(B, 'DISTORTED', R)], construct=R)
        self.assertEqual(d['analysis']['matrix'][0], [0, 0, 1, 0])
        self.assertEqual(d['analysis']['prevalence']['FULL']['reader_a'], 1)

    def test_25_reject_ambiguous_roster(self):
        for workshops, units, readers, returns in [
            ([W]*2, [], [A, B], []), ([W], [(W, U)]*2, [A, B], []),
            ([W], [], [A, A], []), ([W], [], [A, B], [(W, A)]*2),
            ([W], [('bad', U)], [A, B], []), ([W], [(W, ' ')], [A, B], []),
        ]:
            with self.assertRaises(ValueError):
                reconcile(workshops, units, readers, returns, [], D, complete=True, no_report=())

    def test_26_cluster_intervals_against_fraction_oracle(self):
        # Unequal cluster sizes. Keep every item when a cluster is drawn twice.
        groups = {'a': [(Y, Y)]*3, 'b': [(N, Y)], 'c': [(Y, N), (N, N)]}
        units = [(w, str(i)) for w, g in groups.items() for i in range(len(g))]
        rows = [row(r, value, w=w, u=u) for w, u in units
                for r, value in zip((A, B), groups[w][int(u)])]
        result = run(rows, units, list(groups))['analysis']

        def oracle(keys):
            pairs = [p for k in keys for p in groups[k]]
            n = len(pairs)
            po = Fraction(sum(a == b for a, b in pairs), n)
            p = Fraction(sum(int(x == Y) for pair in pairs for x in pair), 2*n)
            chance = 2*p*(1-p)
            de = chance*Fraction(2*n, 2*n-1)
            return dict(agreement=po, ac1=(po-chance)/(1-chance),
                        alpha=1-(1-po)/de if de else None)

        rng = Random(20261226)
        draws = [oracle([rng.choice('abc') for _ in groups]) for _ in range(40)]
        for key, expected in oracle('abc').items():
            self.assertAlmostEqual(result['estimates'][key], float(expected), delta=1e-12)
            ci = result['exploratory_ci95'][key]
            valid = sorted(float(d[key]) for d in draws if d[key] is not None)
            self.assertEqual(ci['valid'], len(valid))
            if len(valid) < 40 or len(set(valid)) == 1:
                self.assertIsNone(ci['bounds'])
            else:
                for x, y in zip(ci['bounds'], [valid[1], valid[38]], strict=True):
                    self.assertAlmostEqual(x, y, delta=1e-12)
            for omitted in groups:
                value = oracle([k for k in groups if k != omitted])[key]
                self.assertAlmostEqual(result['leave_one_out'][omitted][key], float(value), delta=1e-12)
