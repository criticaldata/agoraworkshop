"""Offline checks for the retained workshop export, not a source authentication tool."""
import hashlib
import json
import re
import sqlite3
import stat
import sys
import zipfile
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path


def require(condition):
    if not condition:
        raise ValueError("invalid export")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(items):
    result = dict(items)
    require(len(result) == len(items))
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=lambda _: require(False))


def identity(value):
    require(isinstance(value, str) and value.strip() == value and value)
    return value


def indexed(items, key):
    require(isinstance(items, list))
    result = {identity(row[key]): row for row in items}
    require(len(result) == len(items))
    return result


def fingerprint(value, prefix=True):
    pattern = ("sha256:" if prefix else "") + "[0-9a-f]{64}"
    require(re.fullmatch(pattern, value))
    return value


def integer(value):
    require(type(value) is int and value >= 0)
    return value


def check_snapshot(path):
    """For isolated static snapshots only. Never ignore live database sidecars."""
    require(path.is_file() and not path.is_symlink())
    for suffix in ("-wal", "-shm", "-journal"):
        require(not Path(str(path) + suffix).exists())
    with path.open("rb") as stream:
        require(stream.read(16) == b"SQLite format 3\0")
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        for check in ("quick_check", "integrity_check"):
            require(db.execute("PRAGMA " + check).fetchall() == [("ok",)])
        require(db.execute("PRAGMA foreign_key_check").fetchone() is None)
        require(db.execute("SELECT 1 FROM sqlite_schema WHERE type='table'").fetchone())


def members(path):
    require(path.stat().st_size <= 128 * 1024**2)
    files = {}
    seen = set()
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        require(0 < len(entries) <= 2048)
        require(sum(e.file_size for e in entries) <= 128 * 1024**2)
        for e in entries:
            name = e.filename
            require(e.orig_filename == name and name.casefold() not in seen)
            seen.add(name.casefold())
            require(re.fullmatch(r"(?:[A-Za-z0-9_-]+/)?[A-Za-z0-9_-][A-Za-z0-9_.-]*", name))
            require(stat.S_IFMT(e.external_attr >> 16) in (0, stat.S_IFREG))
            require(not e.flag_bits & 1 and 0 < e.file_size <= 16 * 1024**2)
            require(e.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))
            files[name] = archive.read(e)  # includes CRC check, no extraction
            require(len(files[name]) == e.file_size)
    register = files.pop("SHA256SUMS.txt").decode("utf-8").splitlines()
    require(len(register) == len(files))
    require(set(register) == {sha(data) + "  " + name for name, data in files.items()})
    return files


def fragments(row, files):
    prefix = row["workshop"] + "/"
    found = {}
    end = 0
    for rec in sorted(row["records"], key=lambda r: r["byte_start"]):
        name = rec["path"]
        require(name.startswith(prefix) and name.endswith(".json") and name not in found)
        start = integer(rec["byte_start"])
        require(start >= end and integer(rec["byte_length"]) == len(files[name]))
        require(sha(files[name]) == rec["sha256"])
        end = start + len(files[name])
        found[name] = decode(files[name])
    require(set(found) == {name for name in files if name.startswith(prefix)})
    return {name[len(prefix):]: obj for name, obj in found.items()}


def add_once(seen, value):
    require(identity(value) not in seen)
    seen.add(value)


def call_checks(call, person, seen):
    for key in ("call_id", "request_artifact_ref", "raw_artifact_ref"):
        add_once(seen[key], call[key])
    for key in ("provider", "model", "configuration"):
        require(call[key] == person[key])
    for key in ("system_prompt_hash", "user_prompt_hash", "context_hash", "raw_response_hash"):
        fingerprint(call[key])
    start = datetime.fromisoformat(call["request_started_at"])
    end = datetime.fromisoformat(call["request_ended_at"])
    require(start.tzinfo and end.tzinfo and start <= end)
    # Retained, single-success profile only. Never normalize retries or other outcomes.
    require(integer(call["attempt"]) == 1 and call["previous_attempt_ids"] == [])
    require(call["terminal_status"] == "success")
    usage = call["usage"]
    require(set(usage) == {"inputTokens", "outputTokens"})
    for value in usage.values():
        integer(value)
    refs = call["context_message_ids"]
    require(isinstance(refs, list) and len(set(refs)) == len(refs))
    for ref in refs:
        identity(ref)


def workshop(row, records, slots, counts, seen):
    name, run = row["workshop"], row["run_id"]
    report = name[0] in "BD"
    people = indexed(records.pop("participants.json"), "id")
    require(len(people) == 3 and set(people) == set(slots))
    ledger = records.pop("provider_calls.json")
    calls = indexed(ledger, "operation_key")
    require(integer(row["provider_calls"]) == len(calls))
    tally = Counter(c["participant_id"] for c in ledger)
    for pid, p in people.items():
        s = slots[pid]
        require(s["run_id"] == run and integer(s["calls"]) == tally[pid])
        require(isinstance(p["configuration"], dict))
        for key in ("provider", "model"):
            require(identity(p[key]) == s[key])

    expected = {f"round:{n}:{p}" for n in range(1, 7) for p in people}
    times = ["t0", "t1"] + (["t2"] if report else [])
    expected.update(f"{t}:{p}" for t in times for p in people)
    if report:
        expected.update(("report:draft", "report:review1", "report:review2", "report:revised"))
    require(set(calls) == expected)
    artifacts = {}
    phases = []
    for op, call in calls.items():
        pid = call["participant_id"]
        require(call["run_id"] == run and pid in people)
        call_checks(call, people[pid], seen)
        stage, suffix = op.split(":", 1)
        if stage != "report":
            require(op.split(":")[-1] == pid)
        if stage == "round":
            phases.append(int(suffix.split(":")[0]))
            continue
        if stage == "report":
            phases.append({"draft": 8, "review1": 9, "review2": 9, "revised": 10}[suffix])
            if suffix == "revised":
                continue
            kind, audience = "report." + suffix, "reviewer-isolated"
        else:
            phases.append({"t0": 0, "t1": 7, "t2": 11}[stage])
            kind, audience = "checkpoint." + stage, "private-agent"
            counts[stage] += 1
        obj = records.pop(f"{kind}_{pid}.json")
        require(obj["kind"] == kind and obj["visibility"] == audience)
        require(obj["run_id"] == run and obj["owner_id"] == pid)
        artifacts[op] = obj["artifact_id"]
        text = identity(obj["content"].strip())
        require(text != "[success]")
        encoded = json.dumps(obj["content"], ensure_ascii=False).encode()
        require(obj["content_hash"] == "sha256:" + sha(encoded))
    require(not records and phases == sorted(phases))
    for op, call in calls.items():
        if op.startswith("report:review") or op == "report:revised":
            continue
        pid = call["participant_id"]
        refs = call["context_message_ids"]
        if op.startswith("t0:"):
            require(not refs)
        previous = {"t1": ["t0"], "t2": ["t0", "t1"]}.get(op.split(":")[0], [])
        require([ref for ref in refs if ref in seen["artifact_id"]] ==
                [artifacts[t + ":" + pid] for t in previous])
    if report:
        writer = calls["report:draft"]["participant_id"]
        require(calls["report:revised"]["participant_id"] == writer)
        parents = [artifacts["report:draft"]]
        owners = {writer}
        for op in ("report:review1", "report:review2"):
            require(calls[op]["context_message_ids"] == parents[:1])
            parents.append(artifacts[op])
            owners.add(calls[op]["participant_id"])
        require(owners == set(people))
        require(set(calls["report:revised"]["context_message_ids"]) == set(parents))
        counts.update(drafts=1, reviews=2)
    counts.update(calls=len(calls), assignments=len(people))


def verify(path):
    files = members(path)
    counts = Counter(files=len(files) + 1, checksums=len(files),
                     json=sum(k.endswith(".json") for k in files))
    require(files.pop("READ_ME_FIRST.txt"))
    index = decode(files.pop("INDEX.json"))
    identity(index["campaign_id"])
    rows = indexed(index["workshops"], "workshop")
    require(set(rows) == {f"{arm}{rep}" for arm in "ABCD" for rep in range(1, 4)})
    slots = decode(files.pop("Model_slots_verified.json"))
    require({s["workshop"] for s in slots} == set(rows))
    seen = {k: set() for k in ("call_id", "request_artifact_ref", "raw_artifact_ref",
                               "artifact_id", "run_id", "source_filename", "source_bundle_sha256",
                               "manifest_hash")}
    # Pre-index all exported artifacts so a reference cannot escape into a later workshop.
    groups = {name: fragments(row, files) for name, row in rows.items()}
    for group in groups.values():
        for key, obj in group.items():
            if key not in ("participants.json", "provider_calls.json"):
                add_once(seen["artifact_id"], obj["artifact_id"])
    for name, row in rows.items():
        for k in ("run_id", "source_filename", "source_bundle_sha256", "manifest_hash"):
            add_once(seen[k], row[k])
        fingerprint(row["manifest_hash"])
        fingerprint(row["source_bundle_sha256"], prefix=False)
        assignments = indexed([s for s in slots if s["workshop"] == name], "slot")
        workshop(row, groups[name], assignments, counts, seen)
    require(all("/" in n and n.split("/")[0] in rows for n in files))
    counts.update(workshops=len(rows), indexed=len(files), manifests=len(seen["manifest_hash"]),
                  bundles=len(seen["source_bundle_sha256"]))
    return dict(counts)


def main(args):
    if len(args) != 2 or args[0] not in ("export", "snapshot"):
        print("Usage: verify_export.py {export|snapshot} FILE")
        return 2
    try:
        path = Path(args[1]).resolve(strict=True)
        if Path(__file__).resolve().parents[2] in path.parents:
            raise ValueError("external input required")
        result = {}
        if args[0] == "export":
            result = verify(path)
        else:
            check_snapshot(path)
    except Exception:
        # A path, ZIP member, value, or exception text can identify a protected source.
        print('{"status":"FAILED_OR_UNAVAILABLE"}')
        return 1
    print(json.dumps(dict(status="PASS", scope=args[0], counts=result), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
