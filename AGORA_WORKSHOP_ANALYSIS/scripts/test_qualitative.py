"""Synthetic schema, UTF-16, evidence, and aggregation tests."""

from copy import deepcopy
import json
import unittest

if __package__:
    from . import qualitative as qual
    from .test_operational import metadata
else:
    import qualitative as qual
    from test_operational import metadata


def label(code, start=2, end=4, quote="🧪"):
    return dict(code_id=code, start_utf16=start, end_utf16=end, quote=quote)


def entry(ws, round_, slot, *, status="assessed", labels=(), refs=()):
    return dict(workshop=ws, round=round_, slot=slot, source_id=f"restricted-{ws}-{round_}-{slot}",
                status=status, text=None if status == "not_assessable" else "A 🧪 e\u0301\r\nprivate-marker",
                labels=list(labels), context_refs=list(refs))


def bundle():
    return dict(schema_version=1, evidence_class="SYNTHETIC_VALIDATION", source_scope="retained_public",
                codes=[dict(code_id=code, kind=kind) for code, kind in
                       (("proposal", "discourse"), ("qualification", "discourse"),
                        ("autonomy", "theme"), ("vulnerability", "theme"))],
                coverage={"C1": "complete_workshop", "D1": "selected_passages"},
                contributions=[entry("C1", r, s) for r in range(1, 7) for s in qual.SLOTS]
                + [entry("D1", 1, "P2", status="selected_passage", labels=[label("autonomy")])],
                operator_metadata=metadata())


def lookup(result, field, **match):
    return next(row for row in result[field] if all(row[key] == value for key, value in match.items()))


class QualitativeTests(unittest.TestCase):
    def test_utf16_handles_astral_combining_crlf_and_rejects_split_pairs(self):
        source = "A 🧪 e\u0301\r\n"
        self.assertEqual(qual.utf16_span(source, 2, 4), "🧪")
        self.assertEqual(qual.utf16_span(source, 5, 7), "e\u0301")
        self.assertEqual(qual.utf16_span(source, 7, 9), "\r\n")
        for start, end in ((2, 3), (3, 4), (-1, 2), (4, 4), (7, 10), (True, 2), (2, 4.0)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                qual.utf16_span(source, start, end)
        with self.assertRaises(ValueError):
            qual.utf16_span("a\ud800", 0, 1)

    def test_multilabel_counts_contributions_and_observes_evidence_limits(self):
        data = bundle()
        first, second = data["contributions"][0], data["contributions"][3]
        first["labels"] = [label("proposal"), label("proposal", 5, 7, "e\u0301"),
                           label("qualification"), label("autonomy")]
        second["labels"] = [label("proposal"), label("qualification")]
        second["context_refs"] = [first["source_id"]]
        result = qual.analyze(data)
        for code in ("proposal", "qualification"):
            row = lookup(result, "balanced_cd_discourse_profiles", workshop="C1", model="Gemma", code_id=code)
            self.assertEqual((row["coded"], row["assessable"], row["proportion"]), (2, 6, 2 / 6))
        rows = [r for r in result["balanced_cd_discourse_profiles"] if r["workshop"] == "C1" and r["model"] == "Gemma"]
        self.assertEqual(sum(r["coded"] for r in rows), 4)  # two coded turns, two labels each
        for ws, code, expected, n in (
            ("C1", "autonomy", "PRESENT", 1),
            ("C1", "vulnerability", "NOT_OBSERVED_IN_COMPLETE_REVIEW", 0),
            ("D1", "autonomy", "PRESENT", 1),
            ("D1", "vulnerability", "NOT_ASSESSABLE", None),
            ("A1", "autonomy", "NOT_ASSESSABLE", None),
        ):
            row = lookup(result, "thematic_matrix", workshop=ws, code_id=code)
            self.assertEqual((row["status"], row["evidenced_contributions"]), (expected, n))
        selected = lookup(result, "balanced_cd_discourse_profiles", workshop="D1", model="Gemini", code_id="proposal")
        self.assertIsNone(selected["assessable"])
        self.assertIsNone(selected["proportion"])
        self.assertEqual(selected["unavailable_reason"], "complete_workshop_review_unavailable")
        serialized = json.dumps(result, ensure_ascii=False)
        for private in ("restricted-C1", "private-marker", "🧪", "context_refs", "start_utf16", "operator-fixture"):
            self.assertNotIn(private, serialized)
        self.assertEqual(result, qual.analyze(dict(data, contributions=list(reversed(data["contributions"])))))

    def test_unknown_and_unassessable_are_not_observed_zeroes(self):
        data = bundle()
        for i in range(0, 18, 3):
            data["contributions"][i].update(status="not_assessable", text=None)
        result = qual.analyze(data)
        counts = lookup(result, "coverage", workshop="C1")
        self.assertEqual((counts["assessed"], counts["not_assessable"], counts["unknown"]), (12, 6, 0))
        theme = lookup(result, "thematic_matrix", workshop="C1", code_id="autonomy")
        self.assertEqual(theme["status"], "NOT_ASSESSABLE")
        for model, denominator, numer, prop in (("Gemma", 0, None, None), ("Qwen", 6, 0, 0)):
            row = lookup(result, "balanced_cd_discourse_profiles", workshop="C1", model=model, code_id="proposal")
            self.assertEqual((row["assessable"], row["coded"], row["proportion"]), (denominator, numer, prop))
        del data["operator_metadata"]
        result = qual.analyze(data)
        row = lookup(result, "balanced_cd_discourse_profiles", workshop="C1", model="Gemma", code_id="proposal")
        self.assertIsNone(row["assessable"])
        self.assertEqual(row["unavailable_reason"], "operator_binding_unavailable")

    def test_refuses_incoherent_review_and_span_schema(self):
        bad = {
            "normalization": dict(labels=[label("proposal", 5, 7, "é")]),
            "mismatched quote": dict(labels=[label("proposal", quote="not the source")]),
            "split surrogate": dict(labels=[label("proposal", 2, 3)]),
            "unknown code": dict(labels=[label("other")]),
            "duplicate span": dict(labels=[label("proposal"), label("proposal")]),
            "unassessable with content": dict(status="not_assessable", labels=[label("proposal")]),
            "future reference": dict(context_refs=["restricted-C1-2-P1"]),
            "cross-workshop reference": dict(context_refs=["restricted-D1-1-P2"]),
            "dangling reference": dict(context_refs=["missing"]),
            "self reference": dict(context_refs=["restricted-C1-1-P1"]),
            "invalid round": dict(round=True),
            "unpaired surrogate": dict(text="x\ud800"),
            "raw extra field": dict(private_prompt="should not be here"),
        }
        for case, patch in bad.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                data = bundle()
                data["contributions"][0].update(patch)
                qual.analyze(data)
        data = bundle()
        data["contributions"].pop(0)
        with self.assertRaisesRegex(ValueError, "all 18"):
            qual.analyze(data)
        data = bundle()
        data["contributions"].append(deepcopy(data["contributions"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate contribution"):
            qual.analyze(data)
        data = bundle()
        data["contributions"][-1]["labels"] = []
        with self.assertRaisesRegex(ValueError, "selected passage"):
            qual.analyze(data)
        data = bundle()
        data["source_scope"] = "private"
        with self.assertRaisesRegex(ValueError, "source scope"):
            qual.analyze(data)
        data = bundle()
        a, b = data["contributions"][:2]
        a["context_refs"], b["context_refs"] = [b["source_id"]], [a["source_id"]]
        with self.assertRaisesRegex(ValueError, "cyclic context"):
            qual.analyze(data)


if __name__ == "__main__":
    unittest.main()
