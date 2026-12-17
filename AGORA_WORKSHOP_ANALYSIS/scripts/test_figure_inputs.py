import unittest
from collections import Counter
from prepare_inputs import schedule
from run_all import read
class FigureInputTests(unittest.TestCase):
    def test_schedule(self):
        rows=schedule()
        self.assertEqual(len(rows),330)
        self.assertEqual(Counter(r["stage"] for r in rows),{"Public":216,"T0":36,"T6":36,"TR":18,"Report":24})
        self.assertEqual(Counter(r["model"] for r in rows),{"Gemma":220,"Gemini":55,"Qwen":55})
        self.assertEqual(set(r["evidence_class"] for r in rows),{"DESIGN_DERIVED"})
    def test_balanced_public_exposure(self):
        rows=[r for r in schedule() if r["stage"]=="Public" and r["condition"] in "CD"]
        cross=Counter((r["workshop"],r["model"]) for r in rows)
        self.assertEqual(len(cross),18)
        self.assertEqual(set(cross.values()),{6})
    def test_report_writers(self):
        rows=[r for r in schedule() if r["report_role"]=="Draft" and r["condition"]=="D"]
        self.assertEqual(set(r["model"] for r in rows),{"Gemma","Gemini","Qwen"})
    def test_phase0_separation(self):
        r=read("01_MVP_PHASE_0/data/reported_runs.json"); m=read("01_MVP_PHASE_0/results/local_mock_recomputation.json")
        self.assertEqual(len(r["six_runs"]),6)
        self.assertTrue(all(x["evidence_class"]=="REPORTED_AGGREGATE" for x in r["six_runs"]))
        self.assertEqual([x["context_references"] for x in m],[272,326])
        self.assertEqual([x["manifest_mismatch_count"] for x in m],[0,0])
        self.assertTrue(all(x["provider"]=="mock" for x in m))
    def test_boundary(self):
        d=read("02_PHASE_1A/results/offline_validation.json")["cross_version"]
        self.assertEqual([v["invalid_count"] for v in d.values()],[16,16])
        self.assertEqual(d["master"]["no_public_or_disclosure"],0)
        self.assertEqual(d["integrated_wp06"]["no_public_or_disclosure"],16)
