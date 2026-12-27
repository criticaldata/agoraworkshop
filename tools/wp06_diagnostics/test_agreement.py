import unittest
from agreement import analyze


class Diagnostics(unittest.TestCase):
    def test_rare(self):
        rows = [(str(i % 6), str(i), int(i < 2)+1, int(i < 1)+1, 'paired')
                for i in range(30)]
        r = analyze(rows, (2, 1), 200)
        self.assertEqual(r['matrix'], [[1, 1], [0, 28]])
        self.assertAlmostEqual(r['estimates']['alpha'], 1-59/171)
        self.assertAlmostEqual(r['estimates']['ac1'], 1-1/30/.905)
        self.assertAlmostEqual(r['prevalence'][2]['specific'], 2/3)
        self.assertEqual(r, analyze(rows[::-1], (2, 1), 200))
        self.assertIsNone(r['exploratory_ci95']['alpha']['bounds'])
        self.assertEqual(len(r['leave_one_out']), 6)

    def test_coverage(self):
        rows = [('x', s, None, None, s) for s in
                ('structural', 'nonassessable', 'missing')]
        r = analyze(rows, 'ab')
        self.assertEqual(r['applicable'], 2)
        self.assertEqual(r['excluded_rate'], 1)
        self.assertIsNone(r['estimates']['ac1'])

    def test_constant(self):
        r = analyze([('x', '1', 'a', 'a', 'paired')], 'ab')
        self.assertIsNone(r['estimates']['alpha'])
        self.assertEqual(r['estimates']['ac1'], 1)
        self.assertFalse(r['exploratory_ci95'])

    def test_invalid(self):
        row = ('x', '1', 'a', 'b', 'paired')
        for rows in ([row, row], [row[:-1]+('missing',)], [row]):
            with self.assertRaises(ValueError):
                analyze(rows, 'ac' if len(rows) == 1 else 'ab')

    def test_clusters(self):
        rows = [('x', str(i), 'a', 'a', 'paired') for i in range(4)]
        rows.append(('y', '1', 'a', 'b', 'paired'))
        r = analyze(rows, 'abc', 200)
        self.assertEqual(r['leave_one_out']['x']['agreement'], 0)
        self.assertEqual(r['exploratory_ci95']['agreement']['bounds'], [0, 1])
