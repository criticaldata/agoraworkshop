"""Strict, offline verification and restricted descriptive analysis of a corpus handoff."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median

WORKSHOPS = {f"{condition}{rep}" for condition in "ABCD" for rep in (1, 2, 3)}
SLOTS = ("P1", "P2", "P3")
HEX = r"[0-9a-f]{64}"
MARKERS = {
    "agreement_wording": r"\b(?:I agree|I concur|I endorse|we agree|I support)\b",
    "qualification_wording": r"\b(?:however|I partially agree|I agree in part|provided that|I agree, but)\b",
    "objection_wording": r"\b(?:I disagree|I object|I reject|I challenge|I cannot support)\b",
    "withdrawal_wording": r"\b(?:I withdraw|I retract|I no longer support|I concede)\b",
    "participant_reference": r"\bparticipant\s+\d+\b",
}


def require(ok, context):
    if not ok:
        raise ValueError(context)


def digest(data):
    return sha256(data).hexdigest()


def json_text_hash(text):
    return "sha256:" + digest(json.dumps(text, ensure_ascii=False).encode("utf-8"))


def read_json(path):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, f"Duplicate JSON key in {path.name}")
            out[key] = value
        return out
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def file_hashes(root):
    rows = {}
    for line in (root / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(rf"({HEX})  ([A-Za-z0-9_.\-/]+)", line)
        require(match, "Invalid manifest line")
        expected, name = match.groups()
        path = root / name
        require(not name.startswith("/") and all(p not in ("", ".", "..") for p in name.split("/")), "Unsafe manifest path")
        require(name.casefold() not in {n.casefold() for n in rows}, "Duplicate manifest path")
        require(path.is_file() and path.resolve().is_relative_to(root.resolve()), f"Missing or unsafe file: {name}")
        require(digest(path.read_bytes()) == expected, f"File hash mismatch: {name}")
        rows[name] = expected
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    require(actual == {*rows, "SHA256SUMS.txt"}, "Manifest does not match the file inventory")
    return rows


def parse_timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.utcoffset() is not None, "Missing timestamp timezone")
    return dt


def transcript_text(data):
    sections = [f"AGORA Phase 1A | {data['workshop']} | {data['run_id']}"]
    if notice := data["opening_notice"]:
        sections.append("[Opening notice to participants]\n" + notice["content"])
    for item in data["turns"]:
        sections.append(f"[Turn {item['turn']:02d} | Round {item['round']} | {item['speaker']}]\n" + item["content"])
    return "\n\n".join(sections)


def verify(root):
    hashes = file_hashes(root)
    expected = {"INDEX.json", "READ_ME_FIRST.txt"}
    for workshop in WORKSHOPS:
        names = ["originals.json", "transcript.txt", "round_prompts.json"]
        if workshop[0] in "BD":
            names.append("collective_report.txt")
        expected.update(f"{workshop}/{name}" for name in names)
    require(set(hashes) == expected and len(hashes) == 44, "Unexpected corpus inventory")
    index = read_json(root / "INDEX.json")
    roster = index["workshops"]
    require(len(roster) == len(WORKSHOPS) and {r["workshop"] for r in roster} == WORKSHOPS, "Invalid workshop roster")
    docs, ids, runs, prompt_hashes = {}, set(), set(), set()
    for row in sorted(roster, key=lambda r: r["workshop"]):
        w, run = row["workshop"], row["run_id"]
        enabled = w[0] in "BD"
        d = read_json(root / w / "originals.json")
        require(d["workshop"] == w and d["run_id"] == run and run not in runs and run, f"{w}: run identity")
        runs.add(run)
        require(d["report_enabled"] is enabled and row["report_status"] == ("original final" if enabled else "no report by design"), f"{w}: report applicability")
        require(row["transcript"] == f"{w}/transcript.txt", f"{w}: transcript path")
        require(row["report_file"] == (f"{w}/collective_report.txt" if enabled else None), f"{w}: report path")
        require(all(re.fullmatch(HEX, row[k]) for k in ("source_bundle_sha256", "publication_export_sha256")), f"{w}: invalid declared source digest")
        turns, report, notice = d["turns"], d["original_collective_report"], d["opening_notice"]
        require(len(turns) == row["turns"] == 18, f"{w}: wrong turn count")
        require((report is not None) == (notice is not None) == enabled, f"{w}: report/notice mismatch")
        for n, item in enumerate(turns, 1):
            r = (n - 1) // 3 + 1
            require((item["turn"], item["round"], item["speaker"], item["kind"]) == (n, r, SLOTS[(n - 1) % 3], f"round.{r}"), f"{w}: execution order, speaker or round at turn {n}")
        artifacts = ([notice] if enabled else []) + turns + ([report] if enabled else [])
        for item in artifacts:
            key = item["artifact_id"]
            require(item["run_id"] == run and key and key not in ids, f"{w}: invalid artifact identity")
            ids.add(key)
            text = item["content"]
            require(isinstance(text, str) and text.strip() and json_text_hash(text) == item["content_hash"], f"{w}: invalid content hash")
        timestamps = [parse_timestamp(item["created_at"]) for item in artifacts]
        require(timestamps == sorted(timestamps), f"{w}: invalid timestamp order")
        require((root / row["transcript"]).read_bytes() == transcript_text(d).encode(), f"{w}: readable transcript differs")
        if enabled:
            require(notice["kind"] == "condition.report-disclosure" and report["kind"] == "report.revised", f"{w}: incorrect stage")
            require(timestamps[0] <= timestamps[1] and timestamps[-2] <= timestamps[-1], f"{w}: stage timestamps")
            require((root / row["report_file"]).read_bytes() == report["content"].encode(), f"{w}: readable report differs")
        prompt_hashes.add(hashes[f"{w}/round_prompts.json"])
        prompts = read_json(root / w / "round_prompts.json")
        require([p["number"] for p in prompts] == list(range(1, 7)) and all(p["topic"].strip() and p["prompt"].strip() for p in prompts), f"{w}: invalid round prompts")
        docs[w] = d
    require(len(prompt_hashes) == 1, "Round-prompt files differ across workshops")
    return index, hashes, docs


def lexical_words(text):
    return len(re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", text))


def excerpt(item, start, end):
    text = item["content"]
    require(0 <= start < end <= len(text), "Quoted span out of bounds")
    return {"artifact_id": item["artifact_id"], "content_hash": item["content_hash"],
            "start_codepoint": start, "end_codepoint": end,
            "start_utf16": len(text[:start].encode("utf-16-le")) // 2,
            "end_utf16": len(text[:end].encode("utf-16-le")) // 2,
            "quotation": text[start:end]}


def analyze(index, docs):
    turns, reports, workshops, proposals, slots, rounds = [], [], [], [], [], []
    for w, d in docs.items():
        items = d["turns"]
        counts, seconds = Counter(), []
        prev = None
        for item in items:
            ts = parse_timestamp(item["created_at"])
            gap = None if prev is None else (ts - prev).total_seconds()
            if gap is not None:
                seconds.append(gap)
            prev = ts
            n = lexical_words(item["content"])
            counts[item["speaker"]] += n
            turns.append({"workshop": w, **{k: v for k, v in item.items() if k != "content"},
                          "words": n, "codepoints": len(item["content"]), "public_gap_s": gap})
            for marker, pattern in MARKERS.items():
                for match in re.finditer(pattern, item["content"], flags=re.I):
                    proposals.append({"workshop": w, "turn": item["turn"], "round": item["round"], "speaker": item["speaker"],
                                      "marker": marker, "status": "LEXICAL_CUE_NOT_HUMAN_CODE", **excerpt(item, *match.span())})
        total = sum(counts.values())
        require(total > 0, f"{w}: no lexical words")
        for r in range(1, 7):
            group = turns[-18 + 3*(r-1):][:3]
            rounds.append({"workshop": w, "round": r, "contributions": len(group),
                           "words": sum(t["words"] for t in group),
                           "first_created_at": group[0]["created_at"], "last_created_at": group[-1]["created_at"]})
        shares = [counts[p] / total for p in SLOTS]
        for p, share in zip(SLOTS, shares):
            slots.append({"workshop": w, "slot": p, "public_contributions": 6, "words": counts[p], "word_share": share})
        if rep := d["original_collective_report"]:
            n = lexical_words(rep["content"])
            reports.append({"workshop": w, **{k: v for k, v in rep.items() if k != "content"}, "words": n,
                            "transcript_words": total, "report_transcript_word_ratio": n / total,
                            "final_minus_last_public_s": (parse_timestamp(rep["created_at"]) - prev).total_seconds()})
        workshops.append({"workshop": w, "condition": w[0], "replication": int(w[1]), "run_id": d["run_id"],
                          "rounds": 6, "contributions": len(items), "report_status": "ORIGINAL_FINAL" if rep else "NOT_APPLICABLE_BY_DESIGN",
                          "transcript_words": total, "public_span_s": round(sum(seconds), 6), "median_public_gap_s": median(seconds),
                          "max_word_share": max(shares), "normalized_text_hhi": (sum(s*s for s in shares) - 1/3) / (1 - 1/3)})
    return {"campaign_id": index["campaign_id"], "workshops": workshops, "turns": turns, "reports": reports,
            "slots": slots, "rounds": rounds, "lexical_cues": proposals}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--restricted-output", type=Path, required=True)
    args = parser.parse_args()
    out = args.restricted_output.resolve()
    require(not out.is_relative_to(args.corpus.resolve()), "Derived outputs cannot be written into original corpus")
    require(not any((p / ".git").exists() for p in [out, *out.parents] if p.parent != p),
            "Derived outputs must be outside the project Git checkout")
    index, hashes, docs = verify(args.corpus)
    analysis = analyze(index, docs)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "analysis.json", analysis)
    write_json(out / "verification.json", {"verified_file_hashes": hashes, "index": index,
               "reconstructed_exact_transcripts": len(docs), "verbatim_original_reports": len(analysis["reports"]),
               "artifact_text_hashes": len(analysis["turns"]) + 2 * len(analysis["reports"]),
               "upstream_digests": "DECLARED_NOT_REHASHED", "d2_exclusion": "RETAINED_ROSTER_VERIFIED; INTERRUPTION_HISTORY_CUSTODIAN_REPORTED",
               "speaker_model_mapping": "UNAVAILABLE"})
    for name in ("workshops", "rounds", "turns", "reports", "slots", "lexical_cues"):
        records = analysis[name]
        with (out / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
            if records:
                writer = csv.DictWriter(handle, fieldnames=records[0])
                writer.writeheader()
                writer.writerows(records)
    print(f"Verified {len(hashes)} file hashes, {len(docs)} exact transcripts, {len(analysis['turns'])} public turns, {len(analysis['reports'])} exact final reports.")


if __name__ == "__main__":
    main()
