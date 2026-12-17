import unittest
from refine_v3_technical import overhead, technical_jobs

class RefineV3Tests(unittest.TestCase):
    def test_overhead_units_and_clean_denominators(self):
        d=technical_jobs()["P1-F04"][1]
        rows={r["metric"]:r for r in d["overhead"]}
        self.assertAlmostEqual(rows["events"]["percent_change"],100*20/273)
        self.assertAlmostEqual(rows["context_references"]["percent_change"],100*54/272)
        self.assertAlmostEqual(rows["deliveries"]["percent_change"],100*(-5)/108)
        self.assertEqual(rows["invocations"]["percent_change"],20)
        self.assertEqual(d["fault_recovery_fraction"],.75)
    def test_zero_clean_denominator_is_null(self):
        a={k:0 for k in ("invocations","events","context_references","deliveries")}
        self.assertTrue(all(x["percent_change"] is None for x in overhead({"bundles":[a,a]})))
    def test_public_jobs_do_not_include_restricted_figures(self):
        self.assertEqual(set(technical_jobs()),{f"P1-F0{i}" for i in range(1,6)})
