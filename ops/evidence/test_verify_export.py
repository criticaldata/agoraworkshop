"""Generated records only. No filesystem search or access to research sources."""
import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
import warnings
import zipfile
from contextlib import closing, redirect_stdout
from pathlib import Path

from verify_export import check_snapshot, main, verify


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False).encode()


def fixture():
    index = dict(campaign_id="simulation", workshops=[])
    slots = []
    files = {"INDEX.json": index, "Model_slots_verified.json": slots}
    for arm in "ABCD":
        for rep in range(1, 4):
            name = arm + str(rep)
            run = "example-" + name
            people = [dict(id=p, model="toy", provider="dummy", configuration={"x": 1})
                      for p in ("red", "green", "blue")]
            calls = []
            files[name + "/participants.json"] = people
            files[name + "/provider_calls.json"] = calls

            def emit(op, person, kind=None, refs=None):
                pid = person["id"]
                key = run + "-" + str(len(calls))
                hash_value = "sha256:" + digest(key.encode())
                stamp = "2000-01-01T00:00:00Z"
                calls.append(dict(call_id=key, run_id=run, operation_key=op, participant_id=pid,
                                  provider="dummy", model="toy", configuration={"x": 1},
                                  request_started_at=stamp, request_ended_at=stamp,
                                  terminal_status="success", attempt=1, previous_attempt_ids=[],
                                  usage=dict(inputTokens=1, outputTokens=1),
                                  context_message_ids=refs or [], request_artifact_ref="in-" + key,
                                  raw_artifact_ref="out-" + key, system_prompt_hash=hash_value,
                                  user_prompt_hash=hash_value, raw_response_hash=hash_value,
                                  context_hash=hash_value))
                if kind:
                    text = "synthetic π\n"
                    visibility = "private-agent" if kind.startswith("checkpoint") else "reviewer-isolated"
                    files[f"{name}/{kind}_{pid}.json"] = dict(
                        artifact_id="toy-" + key, kind=kind, run_id=run, owner_id=pid,
                        content=text, content_hash="sha256:" + digest(encode(text)),
                        visibility=visibility)
                    return "toy-" + key

            previous = {p["id"]: [] for p in people}

            def checkpoint(t):
                for p in people:
                    prior = previous[p["id"]]
                    prior.append(emit(t + ":" + p["id"], p, "checkpoint." + t, prior.copy()))

            checkpoint("t0")
            for n in range(1, 7):
                for person in people:
                    emit(f"round:{n}:" + person["id"], person)
            checkpoint("t1")
            if arm in "BD":
                draft = emit("report:draft", people[0], "report.draft")
                first = emit("report:review1", people[1], "report.review1", [draft])
                second = emit("report:review2", people[2], "report.review2", [draft])
                emit("report:revised", people[0], refs=[draft, first, second])
                checkpoint("t2")
            for p in people:
                slots.append(dict(workshop=name, run_id=run, slot=p["id"], model="toy",
                                  provider="dummy", calls=sum(c["participant_id"] == p["id"] for c in calls)))
            index["workshops"].append(dict(workshop=name, run_id=run, source_filename=run,
                                           source_bundle_sha256=digest(name.encode()),
                                           manifest_hash="sha256:" + digest(run.encode()),
                                           provider_calls=len(calls)))
    return files


def package(objects, adjust=lambda x: None):
    # Rebuild fragment and file digests, even for semantically invalid fixtures.
    files = {n: encode(v) for n, v in objects.items()}
    index = objects["INDEX.json"]
    for row in index["workshops"]:
        offset = 0
        records = row["records"] = []
        for n, data in files.items():
            if n.startswith(row["workshop"] + "/"):
                records.append(dict(path=n, byte_start=offset, byte_length=len(data), sha256=digest(data)))
                offset += len(data)
    adjust(index)
    files["INDEX.json"] = encode(index)
    files["READ_ME_FIRST.txt"] = b"demo\n"
    files["SHA256SUMS.txt"] = "".join(digest(d) + "  " + n + "\n" for n, d in files.items()).encode()
    return files


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "fixture.zip"
        self.data = fixture()
        self.calls = self.data["A1/provider_calls.json"]

    def write(self, files, duplicate=False):
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as archive:
            for n, data in files.items():
                archive.writestr(n, data)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr("INDEX.json", b"{}")

    def reject(self, files=None, duplicate=False):
        self.write(files or package(self.data), duplicate)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["export", str(self.path)]), 1)
        self.assertEqual(json.loads(output.getvalue()), {"status": "FAILED_OR_UNAVAILABLE"})

    def test_aggregate(self):
        self.write(package(self.data))
        result = verify(self.path)
        self.assertEqual(result, dict(files=136, json=134, checksums=135, indexed=132,
                                     workshops=12, assignments=36, calls=330, t0=36, t1=36,
                                     t2=18, drafts=6, reviews=12, manifests=12, bundles=12))
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["export", str(self.path)]), 0)
        self.assertEqual(json.loads(out.getvalue()), dict(status="PASS", scope="export", counts=result))

    def test_missing_input(self):
        with redirect_stdout(io.StringIO()):
            self.assertNotEqual(main(["export", str(self.path)]), 0)
            self.assertNotEqual(main([]), 0)

    def test_hash(self):
        files = package(self.data)
        files["READ_ME_FIRST.txt"] = b"demo!"
        self.reject(files)

    def test_missing_file(self):
        files = package(self.data)
        del files["INDEX.json"]
        self.reject(files)

    def test_truncated(self):
        files = package(self.data)
        files["INDEX.json"] = files["INDEX.json"][:-1]
        self.reject(files)

    def test_duplicate_member(self):
        self.reject(duplicate=True)

    def test_duplicate_id(self):
        self.calls[1]["call_id"] = self.calls[0]["call_id"]
        self.reject()

    def test_unknown_participant(self):
        self.calls[0]["participant_id"] = "missing"
        self.reject()

    def test_foreign_checkpoint(self):
        self.calls[3]["context_message_ids"] = [self.data["D3/checkpoint.t0_red.json"]["artifact_id"]]
        self.reject()

    def test_inconsistent_navigation(self):
        self.data["Model_slots_verified.json"][0]["model"] = "other"
        self.reject()

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            from verify_export import decode
            decode(b'{"a":1,"a":2}')

    def test_model(self):
        self.calls[1]["model"] = "unassigned"
        self.reject()

    def test_wrong_run(self):
        self.calls[0]["run_id"] = "another"
        self.reject()

    def test_corrupt_index(self):
        self.reject(package(self.data, lambda i: i["workshops"].pop()))

    def test_wrong_length(self):
        self.reject(package(self.data, lambda i: i["workshops"][0]["records"][0].update(byte_length=1)))

    def test_overlap(self):
        self.reject(package(self.data, lambda i: i["workshops"][0]["records"][1].update(byte_start=0)))

    def test_missing_checkpoint(self):
        del self.data["A1/checkpoint.t0_red.json"]
        self.reject()

    def test_wrong_content_digest(self):
        self.data["A1/checkpoint.t0_red.json"]["content"] = "modified"
        self.reject()

    def test_path(self):
        files = package(self.data)
        files["../escape"] = b"fake"
        self.reject(files)

    def test_orphan_review(self):
        review = next(c for c in self.data["B1/provider_calls.json"]
                      if c["operation_key"] == "report:review1")
        review["context_message_ids"] = ["unlinked"]
        self.reject()

    def test_invalid_usage(self):
        self.calls[0]["usage"]["inputTokens"] = -1
        self.reject()

    def test_invalid_status(self):
        self.calls[0]["terminal_status"] = "timeout"
        self.reject()

    def test_invalid_manifest(self):
        self.reject(package(self.data, lambda i: i["workshops"][0].update(manifest_hash="invalid")))

    def test_crlf(self):
        files = package(self.data)
        files["READ_ME_FIRST.txt"] = b"demo\r\n"
        self.reject(files)

    def test_sqlite_corruption(self):
        self.path.write_bytes(b"SQLite format 3\0" + b"X" * 500)
        with self.assertRaises(sqlite3.DatabaseError):
            check_snapshot(self.path)

    def test_static_snapshot_and_wal(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE example(k INTEGER)")
        check_snapshot(self.path)
        Path(str(self.path) + "-wal").touch()
        with self.assertRaises(ValueError):
            check_snapshot(self.path)


if __name__ == "__main__":
    unittest.main()
