from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from recovered_evidence import indexed_slices, expected_operations, qlinear, summarize, timestamp
from primary_corpus import digest


class RecoveredTests(TestCase):
    def test_rotating_writer_and_original_report_chain(self):
        rows = expected_operations(True, {"draft":"P2","review1":"P3","review2":"P1"})
        self.assertEqual(len(rows),31)
        self.assertIn(("report:revised","P2","final"),rows)
        self.assertEqual(len(expected_operations(False)),24)
        with self.assertRaises(ValueError):
            expected_operations(True,{"draft":"P1","review1":"P2","review2":"P2"})

    def test_missing_tokens_not_zero(self):
        def row(s,n):
            return dict(recorded_request_s=s,input_tokens=n,output_tokens=None,
                        terminal_status="success",attempt=1,previous_attempt_count=0)
        a=summarize([row(2,10),row(6,None)])
        self.assertEqual((a["median"],a["iqr"],a["input_tokens_sum"],a["input_tokens_missing"]),(4,2,10,1))
        self.assertIsNone(a["output_tokens_sum"])
        self.assertIsNone(qlinear([],0.25))

    def test_timestamp_offset_and_interpolation(self):
        self.assertEqual(timestamp("2000-01-01T02:00:00+02:00"),timestamp("2000-01-01T00:00:00Z"))
        with self.assertRaises(ValueError):
            timestamp("2000-01-01T00:00:00")
        self.assertAlmostEqual(qlinear([10,0],.95),9.5)

    def test_slices_and_negative_cases(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/"a.json").write_bytes(b"{}")
            (root/"b.json").write_bytes(b"[]")
            hashes={"a.json":digest(b"{}"),"b.json":digest(b"[]")}
            a={"path":"a.json","byte_start":2,"byte_length":2,"sha256":hashes["a.json"]}
            b={"path":"b.json","byte_start":9,"byte_length":2,"sha256":hashes["b.json"]}
            validate=lambda r:indexed_slices(root,{"records":r},hashes,set(hashes))
            self.assertEqual(validate([a,b]),set(hashes))
            for case in ([a],[a,a],[a,b|{"byte_start":3}],[a,b|{"byte_length":1}],[a,b|{"sha256":a["sha256"]}]):
                with self.subTest(case=case), self.assertRaises(ValueError):
                    validate(case)
