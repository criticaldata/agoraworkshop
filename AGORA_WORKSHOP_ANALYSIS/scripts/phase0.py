"""Offline reconstruction from authorized Phase 0 exports. Emits aggregates only."""
import hashlib
from datetime import datetime
import json
from pathlib import Path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def recompute(path):
    path = Path(path)
    def read(name):
        return json.loads((path / (name + ".json")).read_text(encoding="utf-8"))
    def ledger(name):
        return [json.loads(line) for line in (path / (name + ".jsonl")).read_text(encoding="utf-8").splitlines() if line.strip()]
    meta, cfg, manifest = (read(k) for k in ("run_metadata", "canonical_config", "manifest"))
    events, messages, calls, opps = (ledger(k) for k in ("events", "messages", "invocations", "opportunities"))
    first, last = (datetime.fromisoformat(meta[k].replace("Z", "+00:00")) for k in ("started_at", "ended_at"))
    private = cfg["channels"]["private"]
    by_id = {m["message_id"]: m for m in messages}
    seen = leaks = missing = 0
    for call in calls:
        for mid in call["context_message_ids"]:
            seen += 1
            msg = by_id.get(mid)
            if not msg:
                missing += 1
                continue
            who = call["agent_id"]
            allowed = (msg["channel"] == "public" or who == msg["sender_agent_id"] or who in msg["actual_recipients"]
                       or (who == cfg["moderator"]["id"] and private["moderator_observes_private"]))
            leaks += not allowed
    broken = []
    for f in manifest["files"]:
        if Path(f["name"]).name != f["name"]:
            raise ValueError("Invalid manifest member")
        target = path / f["name"]
        if not target.is_file() or target.stat().st_size != f["bytes"] or sha(target) != f["sha256"].removeprefix("sha256:"):
            broken.append(f["name"])
    count = lambda *names: sum(e["event_type"] in names for e in events)
    failed_calls={c["opportunity_id"] for c in calls if c["outcome"] == "infra_failure"}
    return dict(evidence_class="RECOMPUTED_FROM_PRIMARY_DATA", source_kind="PHASE0_MOCK_VALIDATION",
                source_export=path.name, experiment=meta["experiment_id"], provider=meta["provider"],
                duration_s=(last-first).total_seconds(), opportunities=len(opps), invocations=len(calls),
                successful_opportunities=sum(o["resolution"]=="success" for o in opps),
                failed_opportunities=sum(o["resolution"]=="infrastructure_failure" for o in opps),
                public_messages=sum(m["channel"]=="public" for m in messages),
                private_messages=sum(m["channel"]=="private" for m in messages),
                deliveries=count("message_delivered","private_message_delivered"), events=len(events),
                event_sequence_contiguous=[e["sequence"] for e in events]==list(range(1,len(events)+1)),
                transitions_completed=count("state_transition_completed"),
                context_references=seen, context_unresolved=missing, unauthorized_resolvable_references=leaks,
                infra_failures=sum(c["outcome"]=="infra_failure" for c in calls), retries_scheduled=count("retry_scheduled"),
                infra_failed_opportunities=len(failed_calls),
                recovered_opportunities=sum(o["resolution"]=="success" and o["opportunity_id"] in failed_calls for o in opps),
                retry_exhausted=count("retry_exhausted"), manifest_entries=len(manifest["files"]),
                manifest_mismatch_count=len(broken))
