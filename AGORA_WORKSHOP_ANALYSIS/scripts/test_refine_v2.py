import unittest
from copy import deepcopy
from refine_v2 import metrics,matrix_data
from run_all import read

class V2Tests(unittest.TestCase):
    def test_separate_phase0_denominators(self):
        m=metrics(read("01_MVP_PHASE_0/results/local_mock_recomputation.json"))
        self.assertEqual(m["attempts_per_opportunity"],[1,1.2])
        self.assertEqual(m["completion"],[1,.96])
        self.assertEqual(m["fault_affected_opportunities"],4)
        self.assertEqual(m["fault_recovery_fraction"],.75)
        self.assertEqual((m["event_delta"],m["delivery_delta"],m["context_delta"]),(20,-5,54))
    def test_incompatible_opportunity_denominators(self):
        data=read("01_MVP_PHASE_0/results/local_mock_recomputation.json")
        data[1]["opportunities"]=30
        with self.assertRaises(ValueError):metrics(data)
    def fixture(self):
        return {"themes":["x","y"],"cases":[{"id":f"{c}{j}","level":"synopsis","themes":["x"],"evidence_id":f"syn-{c}{j}"} for c in "ABCD" for j in (1,2,3)]}
    def test_synopsis_presence_and_unknown(self):
        rows=matrix_data(self.fixture())
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(r["state"]=="synopsis" for r in rows),12)
        self.assertEqual(sum(r["state"]=="not_assessed" for r in rows),12)
        self.assertTrue(all(r["verified_model"] is None for r in rows))
    def test_reject_untraceable_or_incomplete_roster(self):
        f=self.fixture();f["cases"].pop()
        with self.assertRaises(ValueError):matrix_data(f)
        f=self.fixture();f["cases"][0]["level"]="transcript"
        with self.assertRaises(ValueError):matrix_data(f)
