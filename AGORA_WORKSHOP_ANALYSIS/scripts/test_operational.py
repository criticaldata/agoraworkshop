"""Deterministic synthetic tests; no campaign data or provider calls."""

from copy import deepcopy
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import mock_open, patch

if __package__:
    from . import operational as op
else:
    import operational as op


def metadata(workshops=op.BALANCED):
    return dict(verified=True,
                deployments=[dict(deployment_id=f"operator-fixture-{i}", model_family=model)
                             for i, model in enumerate(op.MODELS)],
                workshops=[dict(workshop=ws, run_id=f"retained-fixture-{ws}",
                                slots={slot: f"operator-fixture-{(i + int(ws[1]) - 1) % 3 if ws[0] in 'CD' else 0}"
                                       for i, slot in enumerate(op.SLOTS)},
                                report_roles=dict(writer="P3", reviewer_1="P1", reviewer_2="P2")
                                if ws[0] in "BD" else None) for ws in workshops])


def bundle():
    return dict(schema_version=1, evidence_class="SYNTHETIC_VALIDATION",
                operator_metadata=metadata(), supplemental_runs=[], attempts=[])


def attempt(ws="C1", slot="P1", stage="PUBLIC", round_=1, n=1,
            outcome="delivered_response", **measurements):
    binding = metadata((ws,))["workshops"][0]
    return dict(run_id=binding["run_id"], deployment_id=binding["slots"][slot],
                slot=slot, stage=stage, round=round_, attempt=n, outcome=outcome, **measurements)


def group(result, lineage="primary", **match):
    return next(row for row in result[lineage] if all(row[key] == value for key, value in match.items()))


class OperationalTests(unittest.TestCase):
    def test_schedule_balance_without_inventing_observations(self):
        data = bundle()
        data["operator_metadata"] = metadata(op.WORKSHOPS)
        result = op.analyze(data)
        cd = result["balanced_cd_public"]
        self.assertEqual(cd["workshops"], list(op.BALANCED))
        self.assertEqual(len(cd["by_workshop"]), 18)
        for model in op.MODELS:
            cells = [row for row in cd["by_workshop"] if row["model"] == model]
            self.assertEqual(sum(row["scheduled"] for row in cells), 36)
            self.assertTrue(all(row["unobserved"] == 6 for row in cells))
            self.assertEqual(cd["across_workshops"][model]["latency_ms"]["missing"], 6)
        exposure = result["exposure"]["primary"]
        self.assertEqual(len(exposure), 330)
        self.assertEqual({m: sum(r["scheduled"] for r in exposure if r["model"] == m)
                          for m in op.MODELS}, {"Gemma": 220, "Gemini": 55, "Qwen": 55})
        first = cd["by_workshop"][0]
        self.assertIsNone(first["response_availability"]["rate"])
        self.assertIsNone(first["metrics"]["total_tokens"]["observed_sum"])

    def test_attempts_outcomes_missingness_recovery_and_partial_resources(self):
        data = bundle()
        data["attempts"] = [attempt(n=2, latency_ms=10, input_tokens=8, output_tokens=0,
                                    response_chars=3, completed=True, output_ceiling=False),
                            attempt(n=1, outcome="timeout", latency_ms=30),
                            attempt(round_=2, outcome="delivered_abstention", input_tokens=2),
                            attempt(round_=3, outcome="delivered_refusal", total_tokens=11),
                            attempt(round_=4, outcome="cancelled"),
                            attempt(ws="C2", slot="P3", latency_ms=80)]
        result = op.analyze(data)
        cell = group(result, workshop="C1", model="Gemma", stage="PUBLIC", round=None)
        self.assertEqual((cell["scheduled"], cell["observed_opportunities"], cell["attempts"]), (6, 4, 5))
        self.assertEqual(cell["retry"], {"numerator": 1, "denominator": 4, "rate": .25})
        self.assertEqual(cell["recovered_observed"], 1)
        self.assertEqual(cell["technical_failure"]["rate"], .2)
        self.assertEqual(cell["response_availability"]["rate"], .75)
        self.assertEqual(cell["response_availability_bounds_on_schedule"], {"lower": .5, "upper": 5 / 6})
        self.assertEqual(cell["terminal_outcomes"]["delivered_abstention"], 1)
        self.assertEqual(cell["terminal_outcomes"]["delivered_refusal"], 1)
        self.assertEqual(cell["attempt_outcomes"]["timeout"], 1)
        self.assertEqual(cell["terminal_outcomes"]["timeout"], 0)
        metrics = cell["metrics"]
        self.assertEqual(metrics["latency_ms"], dict(n=2, missing=3, min=10, q1=15,
                                                     median=20, q3=25, iqr=10, max=30))
        self.assertEqual(metrics["output_tokens"]["observed_sum"], 0)
        self.assertEqual(metrics["output_tokens"]["missing"], 4)
        self.assertEqual(metrics["total_tokens"]["observed_sum"], 19)
        self.assertIsNone(metrics["total_tokens"]["complete_sum"])
        self.assertEqual(metrics["completed"]["denominator"], 1)
        self.assertEqual(metrics["output_ceiling"]["rate"], 0)
        timeout = next(r for r in result["outcome_strata"]["primary"] if r["workshop"] == "C1"
                       and r["model"] == "Gemma" and r["stage"] == "PUBLIC" and r["round"] == 1
                       and r["outcome"] == "timeout")
        self.assertEqual(timeout["metrics"]["latency_ms"]["median"], 30)
        self.assertIsNone(timeout["metrics"]["total_tokens"]["observed_sum"])
        across = result["balanced_cd_public"]["across_workshops"]["Gemma"]["latency_ms"]
        self.assertEqual((across["n"], across["missing"], across["median"]), (2, 4, 50))
        self.assertEqual(result, op.analyze(dict(data, attempts=list(reversed(data["attempts"])))))

    def test_round_resources_and_report_lineage_are_separate(self):
        data = bundle()
        data["supplemental_runs"] = [dict(run_id="restricted-supplement", parent_workshop="D1",
                                         stages=["REPORT_DRAFT", "REPORT_REVISION"])]
        draft = attempt("D1", "P3", "REPORT_DRAFT", None, input_tokens=1, output_tokens=7,
                        completed=False, output_ceiling=True, max_output_tokens=7)
        data["attempts"] = [draft, dict(draft, run_id="restricted-supplement", input_tokens=4, output_tokens=9,
                                       completed=True, output_ceiling=False, max_output_tokens=20),
                            attempt(input_tokens=3, output_tokens=2, total_tokens=6),
                            attempt(round_=2, input_tokens=7, output_tokens=1)]
        result = op.analyze(data)
        query = dict(workshop="D1", model="Qwen", stage="REPORT_DRAFT", round=None)
        original = group(result, **query)
        supplemental = group(result, "supplemental", **query)
        self.assertEqual(original["metrics"]["total_tokens"]["complete_sum"], 8)
        self.assertEqual(supplemental["metrics"]["total_tokens"]["complete_sum"], 13)
        self.assertEqual((original["supplemental_chain"], supplemental["supplemental_chain"]), (None, 1))
        self.assertEqual(original["terminal_output_ceiling"]["rate"], 1)
        self.assertEqual(supplemental["terminal_output_ceiling"]["rate"], 0)
        running = {r["through_round"]: r for r in result["cumulative_primary_public_tokens"]
                   if r["workshop"] == "C1" and r["model"] == "Gemma"}
        self.assertEqual(running[2]["tokens"]["total_tokens"]["complete_sum"], 14)
        self.assertIsNone(running[3]["tokens"]["total_tokens"]["complete_sum"])
        self.assertEqual(running[3]["tokens"]["total_tokens"]["observed_sum"], 14)
        export = json.dumps(result)
        for identifier in ("operator-fixture", "retained-fixture", "restricted-supplement"):
            self.assertNotIn(identifier, export)

    def test_refuses_unverified_incoherent_and_invalid_invocation_exports(self):
        for label, attempts in {
            "raw extra field": [attempt(raw_response="private")],
            "wrong deployment": [dict(attempt(), deployment_id="operator-fixture-1")],
            "run outside retained": [dict(attempt(), run_id="interrupted")],
            "duplicate": [attempt(), attempt()],
            "gap": [attempt(n=2)],
            "retry after delivery": [attempt(), attempt(n=2)],
            "invalid stage": [attempt(stage="TR", round_=None)],
            "invalid report role": [attempt("D1", "P2", "REPORT_DRAFT", None)],
            "bad total": [attempt(input_tokens=3, output_tokens=2, total_tokens=4)],
            "nonfinite": [attempt(latency_ms=float("nan"))],
            "boolean count": [attempt(output_tokens=True)],
            "incompatible termination": [attempt(completed=True, output_ceiling=True)],
        }.items():
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    op.analyze(dict(bundle(), attempts=attempts))
        data = bundle()
        data["operator_metadata"]["verified"] = False
        with self.assertRaisesRegex(ValueError, "verification"):
            op.analyze(data)
        data = bundle()
        data["operator_metadata"]["workshops"].pop()
        with self.assertRaisesRegex(ValueError, "balanced"):
            op.analyze(data)
        data = bundle()
        data["supplemental_runs"] = [dict(run_id="side", parent_workshop="C1", stages=["REPORT_DRAFT"])]
        with self.assertRaisesRegex(ValueError, "supplemental parent"):
            op.analyze(data)
        data = bundle()
        duplicate = deepcopy(data["operator_metadata"]["workshops"][0])
        duplicate["workshop"] = "C2"
        data["operator_metadata"]["workshops"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "retained workshop"):
            op.analyze(data)

        data = bundle()
        data["operator_metadata"]["deployments"].append(dict(deployment_id="other-gemma", model_family="Gemma"))
        data["operator_metadata"]["workshops"][0]["slots"]["P1"] = "other-gemma"
        with self.assertRaisesRegex(ValueError, "mixed deployments"):
            op.analyze(data)

    def test_cli_uses_strict_json_and_never_emits_rejected_input(self):
        good = json.dumps(bundle())
        for raw, expected in ((good, 0), (good.replace('"schema_version": 1',
                                                      '"schema_version": 1, "schema_version": 1'), 2),
                              (good.replace('"verified": true', '"verified": "restricted-marker"'), 2)):
            out, err = StringIO(), StringIO()
            with patch("sys.argv", ["operational.py", "restricted-marker.json"]), \
                    patch("builtins.open", mock_open(read_data=raw)), redirect_stdout(out), redirect_stderr(err):
                if expected:
                    with self.assertRaises(SystemExit) as failure:
                        op.offline_main(op.analyze, "test")
                    self.assertEqual(failure.exception.code, expected)
                else:
                    op.offline_main(op.analyze, "test")
            if expected:
                self.assertEqual(out.getvalue(), "")
                self.assertIn("Analysis refused", err.getvalue())
                self.assertNotIn("restricted-marker", err.getvalue())
            else:
                self.assertEqual(json.loads(out.getvalue())["evidence_class"], "SYNTHETIC_VALIDATION")


if __name__ == "__main__":
    unittest.main()
