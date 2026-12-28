"""Offline joins and summaries for a custodian handoff; keep inputs/outputs off Git."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path, PurePosixPath
from datetime import datetime
import re
from primary_corpus import file_hashes, verify, require, read_json, json_text_hash


def timestamp(s):
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    require(t.utcoffset() is not None, "Timestamp without offset")
    return t


def indexed_slices(root, row, hashes, expected_paths):
    paths, ranges = set(), []
    for record in row["records"]:
        name, start, length = (record[k] for k in ("path", "byte_start", "byte_length"))
        require(name in expected_paths and name not in paths and hashes.get(name)==record["sha256"],
                "Unexpected, duplicate or mismatched indexed path")
        require(type(start) is int and type(length) is int and start>=0 and length>0 and
                (root/name).stat().st_size==length, "Invalid indexed byte range")
        ranges.append((start,start+length))
        paths.add(name)
    require(paths==expected_paths,"Incomplete index")
    ranges.sort()
    require(all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:])), "Indexed ranges overlap")
    return paths


def expected_operations(reporting, roles=None):
    slots = ("P1","P2","P3")
    ops = [(f"t0:{s}",s,f"checkpoint.t0_{s}.json") for s in slots]
    ops += [(f"round:{r}:{s}",s,f"round.{r}") for r in range(1,7) for s in slots]
    ops += [(f"t1:{s}",s,f"checkpoint.t1_{s}.json") for s in slots]
    if reporting:
        require(roles and set(roles)=={"draft","review1","review2"} and set(roles.values())==set(slots),
                "Report roles must be exhausted by distinct workshop slots")
        ops += [(f"report:{role}",s,f"report.{role}_{s}.json")
                for role,s in ((k,roles[k]) for k in ("draft","review1","review2"))]
        ops += [("report:revised",roles["draft"],"final")]
        ops += [(f"t2:{s}",s,f"checkpoint.t2_{s}.json") for s in slots]
    return ops


def qlinear(values, p):
    require(0<=p<=1, "Quantile must be within [0,1]")
    if not values:
        return None
    a=sorted(values)
    i=(len(a)-1)*p
    n=int(i)
    return a[n]+(a[min(n+1,len(a)-1)]-a[n])*(i-n)


def summarize(rows):
    spans = [r["recorded_request_s"] for r in rows]
    result = {"calls":len(rows),"duration_seconds":sum(spans),
              **{label:qlinear(spans,p) for label,p in (
                  ("min",0),("q1",.25),("median",.5),("q3",.75),("p90",.90),("p95",.95),("max",1))},
              "statuses":dict(Counter(r["terminal_status"] for r in rows)),
              "attempts":dict(Counter(r["attempt"] for r in rows)),
              "rows_with_previous_attempts":sum(bool(r["previous_attempt_count"]) for r in rows)}
    result["iqr"]= None if not rows else result["q3"]-result["q1"]
    for key in ("input_tokens","output_tokens"):
        known=[r[key] for r in rows if r[key] is not None]
        result[key+"_sum"]=sum(known) if known else None
        result[key+"_missing"]=len(rows)-len(known)
    return result


def audit(root, primary_root):
    primary,_,originals=verify(primary_root)
    reference={w["workshop"]:w for w in primary["workshops"]}
    index=read_json(root/"INDEX.json")
    hashes=file_hashes(root)
    require(index["campaign_id"]==primary["campaign_id"], "Campaign mismatch")
    items=index["workshops"]
    require(len(items)==len(reference) and {r["workshop"] for r in items}==set(reference), "Retained roster mismatch")
    all_paths={"INDEX.json","Model_slots_verified.json","READ_ME_FIRST.txt"}
    calls, bindings, stages, ids, artifacts, audit_rows = [], [], [], set(), set(), []
    fields=("system_prompt_hash","user_prompt_hash","context_hash","raw_response_hash")
    for row in sorted(items,key=lambda r:r["workshop"]):
        w=row["workshop"]; d=originals[w]; run=d["run_id"]
        require(row["run_id"]==run and row["source_bundle_sha256"]==reference[w]["source_bundle_sha256"],
                "Run or bundle claim mismatch")
        require(re.fullmatch(r"sha256:[0-9a-f]{64}",row["manifest_hash"]) and
                PurePosixPath(row["source_filename"]).name==row["source_filename"],"Invalid source index")
        roles={}
        for rec in row["records"]:
            match=re.fullmatch(rf"{w}/report\.(draft|review1|review2)_(P[123])\.json",rec["path"])
            if match:
                role, slot=match.groups()
                require(role not in roles,"Duplicate report role")
                roles[role]=slot
        design=expected_operations(d["report_enabled"],roles)
        ppaths={f"{w}/participants.json",f"{w}/provider_calls.json"}
        ppaths|={f"{w}/{name}" for _,_,name in design if name.endswith(".json")}
        all_paths|=indexed_slices(root,row,hashes,ppaths)
        members=read_json(root/w/"participants.json")
        member={p["id"]:p for p in members}
        require(len(members)==3 and set(member)=={"P1","P2","P3"},"Invalid participant manifest")
        ledger=read_json(root/w/"provider_calls.json")
        require(len(ledger)==row["provider_calls"]==len(design),"Wrong call count")
        local={}
        if d["opening_notice"]:
            local[d["opening_notice"]["artifact_id"]]=d["opening_notice"]
        output=[]
        turns=iter(d["turns"])
        for operation,slot,name in design:
            if name.endswith(".json"):
                rec=read_json(root/w/name)
                kind=name.rsplit("_",1)[0]
                require(rec["owner_id"]==slot and rec["kind"]==kind and
                        rec["visibility"]==("private-agent" if kind.startswith("checkpoint") else "reviewer-isolated"),
                        "Artifact owner, kind or visibility mismatch")
                source=f"{w}/{name}"
            elif name=="final":
                rec=d["original_collective_report"]; kind=rec["kind"]; source=f"{w}/originals.json#/original_collective_report"
            else:
                rec=next(turns); kind=rec["kind"]; source=f"{w}/originals.json#/turns/{rec['turn']-1}"
                require(rec["speaker"]==slot and kind==name,"Public turn routing mismatch")
            aid=rec["artifact_id"]
            require(rec["run_id"]==run and aid not in artifacts and aid not in local and
                    json_text_hash(rec["content"])==rec["content_hash"],"Artifact identity or content mismatch")
            artifacts.add(aid); local[aid]=rec
            output.append((rec,kind,source))
        if d["opening_notice"]:
            require(d["opening_notice"]["artifact_id"] not in artifacts,"Duplicate notice ID")
            artifacts.add(d["opening_notice"]["artifact_id"])
        previous_start=None
        disposition=Counter()
        for (operation,slot,_),c,(rec,kind,source) in zip(design,ledger,output):
            require(c["operation_key"]==operation and c["participant_id"]==slot and c["run_id"]==run and
                    c["call_id"] and c["call_id"] not in ids,"Duplicate or inconsistent call identity")
            ids.add(c["call_id"])
            p=member[slot]
            require(all(c[k]==p[k] for k in ("provider","model","configuration")),"Provider/model/configuration mismatch")
            start,end,created=map(timestamp,(c["request_started_at"],c["request_ended_at"],rec["created_at"]))
            require(start<=end<=created and (previous_start is None or previous_start<=start),"Invalid call or artifact chronology")
            previous_start=start
            known=c["context_message_ids"]
            require(isinstance(known,list) and len(known)==len(set(known)) and
                    all(a in local and timestamp(local[a]["created_at"])<=start for a in known),
                    "Unknown or future context reference")
            if kind in ("report.review1","report.review2"):
                require(len(known)==1 and local[known[0]]["kind"]=="report.draft","Review not draft-only")
            if kind=="report.revised":
                require({"report.draft","report.review1","report.review2"}<={local[a]["kind"] for a in known},
                        "Revision context missing report input")
            require(all(re.fullmatch(r"sha256:[0-9a-f]{64}",c[k]) for k in fields) and
                    all(isinstance(c[k],str) and c[k] for k in ("raw_artifact_ref","request_artifact_ref")),
                    "Invalid invocation provenance")
            require(type(c["attempt"]) is int and c["attempt"]>=1 and isinstance(c["previous_attempt_ids"],list),
                    "Invalid attempt record")
            ins,outs=c["usage"].get("inputTokens"),c["usage"].get("outputTokens")
            require(all(v is None or type(v) is int and v>=0 for v in (ins,outs)),"Invalid usage")
            disposition[c["terminal_status"]]+=1
            calls.append({"workshop":w,"condition":w[0],"run_id":run,"call_id":c["call_id"],"operation":operation,
                          "operation_class":kind if not kind.startswith("round.") else "public_round",
                          "slot":slot,"provider":p["provider"],"model":p["model"],
                          "input_tokens":ins,"output_tokens":outs,
                          "request_started_at":c["request_started_at"],"request_ended_at":c["request_ended_at"],
                          "recorded_request_s":(end-start).total_seconds(),"terminal_status":c["terminal_status"],
                          "attempt":c["attempt"],"previous_attempt_count":len(c["previous_attempt_ids"]),
                          "context_refs":len(known),"context_ids":known,"provenance":{k:c[k] for k in fields},
                          "output_artifact":rec["artifact_id"],"output_join":"OPERATION_SLOT_TIME_NOT_RAW_RESPONSE"})
            stages.append({"workshop":w,"run_id":run,"stage":kind,"slot":slot,"model":p["model"],
                           "source":source,**rec,"call_id":c["call_id"],"input_artifact_ids":known})
        t0=[x[0] for x in output[:3]]
        first=d["opening_notice"] or d["turns"][0]
        require(all(timestamp(x["created_at"])<=timestamp(first["created_at"]) for x in t0),"T0 order violation")
        for p in members:
            bindings.append({"workshop":w,"run_id":run,"slot":p["id"],"provider":p["provider"],"model":p["model"],
                             "calls":sum(c["participant_id"]==p["id"] for c in ledger)})
        audit_rows.append({"workshop":w,"run_id":run,"source":row["source_filename"],
                           "source_bundle_sha256":row["source_bundle_sha256"],"source_manifest_hash":row["manifest_hash"],
                           "matching_prior_bundle_claim":True,"upstream_ranges_verified":False,
                           "slices":len(row["records"]),"statuses":dict(disposition)})
    require(set(hashes)==all_paths and len(hashes)==135,"Unexpected manifested inventory")
    declared=read_json(root/"Model_slots_verified.json")
    key=lambda r:(r["workshop"],r["slot"])
    require(sorted(declared,key=key)==sorted(bindings,key=key),"Navigation map differs from recomputed joins")
    return calls, bindings, stages, audit_rows, hashes


def summarize_groups(rows, keys):
    groups=defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return [{**dict(zip(keys,k)),**summarize(v)} for k,v in sorted(groups.items())]
