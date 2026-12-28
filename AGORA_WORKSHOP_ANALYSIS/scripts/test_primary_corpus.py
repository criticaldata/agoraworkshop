from copy import deepcopy
from datetime import datetime, timedelta, timezone
import tempfile
from pathlib import Path
import unittest

from primary_blinding import coordinator_labels, synthetic_view
from primary_corpus import analyze, digest, excerpt, json_text_hash, transcript_text, verify, write_json


class PrimaryCorpusTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.rows = []
        for condition in "ABCD":
            for replica in (1, 2, 3):
                w = f"{condition}{replica}"
                path = self.root / w
                path.mkdir()
                reporting = condition in "BD"

                def record(n, kind, text):
                    return {"artifact_id": f"{w}-synthetic-{n}", "content": text, "run_id": f"fixture-{w}", "kind": kind,
                            "created_at": (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=n)).isoformat(),
                            "content_hash": json_text_hash(text)}

                turns = []
                for i in range(18):
                    r = i // 3 + 1
                    turns.append({**record(i + 1, f"round.{r}", "I agree; the café example ☕."), "turn": i+1,
                                  "round": r, "speaker": f"P{i%3+1}"})
                self.put(w, {"workshop": w, "run_id": f"fixture-{w}", "turns": turns, "report_enabled": reporting,
                             "original_collective_report": record(19, "report.revised", "A summary.") if reporting else None,
                             "opening_notice": record(0, "condition.report-disclosure", "A notice.") if reporting else None})
                prompts = [{"number": i, "topic": "Synthetic topic", "prompt": "Synthetic prompt"} for i in range(1, 7)]
                write_json(path / "round_prompts.json", prompts)
                self.rows.append(dict(workshop=w, run_id=f"fixture-{w}", turns=18, transcript=f"{w}/transcript.txt",
                                      report_status="original final" if reporting else "no report by design",
                                      report_file=f"{w}/collective_report.txt" if reporting else None,
                                      source_bundle_sha256="0"*64, publication_export_sha256="1"*64))
        write_json(self.root / "INDEX.json", {"campaign_id": "synthetic", "workshops": self.rows})
        (self.root / "READ_ME_FIRST.txt").write_text("Synthetic fixture.")
        self.manifest()

    def put(self, w, doc):
        dest = self.root / w
        write_json(dest / "originals.json", doc)
        (dest / "transcript.txt").write_bytes(transcript_text(doc).encode())
        if r := doc["original_collective_report"]:
            (dest / "collective_report.txt").write_bytes(r["content"].encode())

    def manifest(self):
        files = sorted(p for p in self.root.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
        rows = "".join(f"{digest(p.read_bytes())}  {p.relative_to(self.root).as_posix()}\n" for p in files)
        (self.root / "SHA256SUMS.txt").write_text(rows, encoding="utf-8")

    def mutate(self, w, edit):
        _, _, docs = verify(self.root)
        d = deepcopy(docs[w])
        edit(d)
        self.put(w, d)
        self.manifest()

    def test_complete_and_structural_non_applicability(self):
        index, file_hashes, docs = verify(self.root)
        result = analyze(index, docs)
        self.assertEqual((len(file_hashes), len(result["turns"]), len(result["reports"])), (44, 216, 6))
        self.assertEqual(sum(x["public_gap_s"] is None for x in result["turns"]), 12)
        self.assertEqual(sum(x["report_status"] == "NOT_APPLICABLE_BY_DESIGN" for x in result["workshops"]), 6)
        self.assertEqual(len(result["lexical_cues"]), 216)
        for w in result["workshops"]:
            self.assertAlmostEqual(w["normalized_text_hhi"], 0)

    def test_tamper_detected(self):
        (self.root / "A1/transcript.txt").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "File hash mismatch"):
            verify(self.root)

    def test_rehashed_but_divergent_transcript_rejected(self):
        (self.root / "A1/transcript.txt").write_bytes(b"changed")
        self.manifest()
        with self.assertRaisesRegex(ValueError, "readable transcript differs"):
            verify(self.root)

    def test_rehashed_wrong_order_rejected(self):
        self.mutate("A1", lambda d: d["turns"][0].update(speaker="P2"))
        with self.assertRaisesRegex(ValueError, "execution order"):
            verify(self.root)

    def test_rehashed_wrong_timestamp_rejected(self):
        self.mutate("A1", lambda d: d["turns"][0].update(created_at="2026-01-01T00:01:00Z"))
        with self.assertRaisesRegex(ValueError, "timestamp order"):
            verify(self.root)

    def test_rehashed_content_hash_mismatch_rejected(self):
        self.mutate("A1", lambda d: d["turns"][0].update(content="rewritten but index unchanged"))
        with self.assertRaisesRegex(ValueError, "invalid content hash"):
            verify(self.root)

    def test_report_stage_must_be_original_pipeline_final(self):
        self.mutate("B1", lambda d: d["original_collective_report"].update(kind="report.supplemental"))
        with self.assertRaisesRegex(ValueError, "incorrect stage"):
            verify(self.root)

    def test_rehashed_wrong_report_applicability_rejected(self):
        self.mutate("A1", lambda d: d.update(report_enabled=True))
        with self.assertRaisesRegex(ValueError, "report applicability"):
            verify(self.root)

    def test_duplicate_id_rejected(self):
        self.mutate("D2", lambda d: d["turns"][1].update(artifact_id=d["turns"][0]["artifact_id"]))
        with self.assertRaisesRegex(ValueError, "invalid artifact identity"):
            verify(self.root)

    def test_manifest_traversal_rejected(self):
        (self.root / "SHA256SUMS.txt").write_text(f"{'0'*64}  ../escape\n")
        with self.assertRaisesRegex(ValueError, "Unsafe manifest path"):
            verify(self.root)

    def test_offsets_count_surrogates_explicitly(self):
        item = {"content": "😀aé", "artifact_id": "fixture", "content_hash": "fixture-hash"}
        q = excerpt(item, 1, 3)
        self.assertEqual((q["quotation"], q["start_utf16"], q["end_utf16"]), ("aé", 2, 4))


class BlindingProposalTest(unittest.TestCase):
    def test_pseudonyms_stable_within_workshop_but_vary_across_workshops(self):
        key = b"x" * 32
        one = coordinator_labels(key, "opaque-1")
        self.assertEqual(one, coordinator_labels(key, "opaque-1"))
        self.assertEqual(len(set(one.values())), 3)
        self.assertGreater(len({tuple(coordinator_labels(key, f"opaque-{i}").values()) for i in range(32)}), 1)

    def test_bad_key_is_rejected(self):
        with self.assertRaises(ValueError):
            coordinator_labels(b"short", "opaque")

    def test_view_omits_metadata_but_does_not_promise_in_text_masking(self):
        labels = coordinator_labels(b"y" * 32, "opaque")
        record = {"speaker": "P1", "round": 1, "text": "P1 may be a free-text leak", "model": "fixture",
                  "condition": "example", "artifact_id": "fixture"}
        [row] = synthetic_view([record], labels)
        self.assertEqual(set(row), {"speaker", "round", "text"})
        self.assertIn("P1", row["text"])


if __name__ == "__main__":
    unittest.main()
