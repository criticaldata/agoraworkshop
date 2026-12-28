"""Offline validation and aggregation of exploratory public-deliberation coding.

Run: python -B qualitative.py normalized.json > derived.json

Private input contract (v1 JSON, not the WP06 annotation scheme):
  schema_version: 1; evidence_class: EXPLORATORY_AI_ASSISTED or
    SYNTHETIC_VALIDATION; source_scope: retained_public;
  codes: [{code_id, kind: discourse|theme}];
  coverage: {A1..D3: complete_workshop|selected_passages} (omission is unknown);
  contributions: [{workshop, round: 1..6, slot: P1..P3,
    source_id: opaque unique source reference, status: assessed|
    selected_passage|not_assessable, text: exact source text or null,
    labels: [{code_id, start_utf16, end_utf16, quote}],
    context_refs: [source_id, ...]}];
  operator_metadata: optional verified operational.py binding or null.

An assessed row is a reviewed full contribution, possibly with no labels.
A selected passage provides positive evidence only. Offsets are zero-based,
half-open UTF-16 code-unit offsets into the exact supplied source string.
Use archive-exact text, with no Unicode or newline normalization. Context
references identify material available at coding time in the exchange and
must not form cycles; they are not inferred response or influence edges. This analyzer does
not produce labels, alter WP06, certify coding, or export source material.
"""

from collections import Counter, defaultdict
import re

if __package__:
    from .operational import (BALANCED, MODELS, SLOTS, WORKSHOPS, obj, offline_main,
                              operator_bindings, require, require_consistent_cd_deployments,
                              rows, token, version)
else:
    from operational import (BALANCED, MODELS, SLOTS, WORKSHOPS, obj, offline_main,
                             operator_bindings, require, require_consistent_cd_deployments,
                             rows, token, version)


def utf16_span(text, start, end):
    """Return an exact UTF-16 span; reject boundaries inside surrogate pairs."""
    require(isinstance(text, str) and type(start) is int and type(end) is int,
            "UTF-16 span type")
    try:
        raw = text.encode("utf-16-le")
        require(0 <= start < end <= len(raw) // 2, "UTF-16 span bounds")
        return raw[2 * start:2 * end].decode("utf-16-le")
    except UnicodeError:
        raise ValueError("Invalid or inconsistent UTF-16 code-point boundaries") from None


def _code_id(value):
    require(isinstance(value, str) and bool(re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value)), "code_id")
    return value


def analyze(document):
    """Validate before producing aggregate evidence cells and C/D profiles."""
    obj(document, "schema_version evidence_class source_scope codes coverage contributions",
        "qualitative document", ("operator_metadata",))
    version(document["schema_version"])
    evidence = document["evidence_class"]
    require(evidence in ("SYNTHETIC_VALIDATION", "EXPLORATORY_AI_ASSISTED"), "evidence_class")
    require(document["source_scope"] == "retained_public", "public retained source scope")
    metadata = document.get("operator_metadata")
    bindings = operator_bindings(metadata) if metadata is not None else {}
    require_consistent_cd_deployments(bindings)

    codes = {}
    for code in rows(document["codes"], "codes"):
        obj(code, "code_id kind", "exploratory code")
        code_id = _code_id(code["code_id"])
        require(code_id not in codes and code["kind"] in ("discourse", "theme"), "exploratory code catalog")
        codes[code_id] = code["kind"]
    require(bool(codes), "empty exploratory code catalog")
    coverage = obj(document["coverage"], "", "coverage", WORKSHOPS)
    require(all(value in ("complete_workshop", "selected_passages") for value in coverage.values()),
            "coverage status")

    positions, sources, counts = set(), {}, defaultdict(Counter)
    positives, assessed_counts, profile_codes = defaultdict(Counter), Counter(), defaultdict(Counter)
    for row in rows(document["contributions"], "contributions"):
        obj(row, "workshop round slot source_id status text labels context_refs", "contribution")
        ws, round_, slot = row["workshop"], row["round"], row["slot"]
        require(ws in WORKSHOPS and ws in coverage and type(round_) is int and 1 <= round_ <= 6
                and slot in SLOTS, "public contribution position or coverage")
        position = ws, round_, slot
        source = token(row["source_id"], "source_id")
        require(position not in positions and source not in sources, "duplicate contribution position or source")
        positions.add(position)
        refs = [token(ref, "context reference") for ref in rows(row["context_refs"], "context_refs")]
        require(source not in refs and len(refs) == len(set(refs)), "self or duplicate context reference")
        sources[source] = (ws, round_, refs)

        text, status, labels = row["text"], row["status"], rows(row["labels"], "labels")
        require(status in ("assessed", "selected_passage", "not_assessable"), "contribution status")
        if status == "not_assessable":
            require(text is None and not labels, "not-assessable contribution carries text or labels")
        else:
            require(isinstance(text, str) and bool(text.strip()), "reviewed public text")
            try:
                text.encode("utf-16-le")
            except UnicodeError:
                raise ValueError("Invalid or inconsistent source Unicode") from None
        if status == "selected_passage":
            require(coverage[ws] == "selected_passages" and labels, "selected passage evidence")

        assigned, spans = set(), set()
        for label in labels:
            obj(label, "code_id start_utf16 end_utf16 quote", "label")
            code = _code_id(label["code_id"])
            require(code in codes, "unregistered exploratory code")
            start, end = label["start_utf16"], label["end_utf16"]
            excerpt = utf16_span(text, start, end)
            require(bool(excerpt.strip()) and excerpt == label["quote"], "exact source quote")
            require((code, start, end) not in spans, "duplicate coded span")
            spans.add((code, start, end))
            assigned.add(code)

        counts[ws][status] += 1
        for code in assigned:
            positives[ws, status][code] += 1
        if status == "assessed" and ws in bindings and coverage[ws] == "complete_workshop":
            model = bindings[ws][2][slot]
            assessed_counts[ws, model] += 1
            profile_codes[ws, model].update(assigned)

    for ws, round_, refs in sources.values():
        for ref in refs:
            other = sources.get(ref)
            require(other is not None and other[0] == ws and other[1] <= round_,
                    "missing, cross-workshop or future context reference")
    active, visited = set(), set()

    def visit(source):
        require(source not in active, "cyclic context references")
        if source not in visited:
            active.add(source)
            for ref in sources[source][2]:
                visit(ref)
            active.remove(source)
            visited.add(source)

    for source in sources:
        visit(source)
    for ws, scope in coverage.items():
        if scope == "complete_workshop":
            require(sum(counts[ws].values()) == 18, "complete workshop requires all 18 public positions")
        else:
            require(sum(counts[ws].values()) > 0, "selected coverage without contribution records")

    matrix, coverage_rows, profiles = [], [], []
    for ws in WORKSHOPS:
        scope = coverage.get(ws, "unknown")
        assessed, selected, not_assessable = (counts[ws][status] for status in
                                              ("assessed", "selected_passage", "not_assessable"))
        coverage_rows.append(dict(workshop=ws, scope=scope, scheduled=18, assessed=assessed,
                                  selected_passage=selected, not_assessable=not_assessable,
                                  unknown=18 - assessed - selected - not_assessable))
        for code in sorted(codes):
            if codes[code] != "theme":
                continue
            observed = positives[ws, "assessed"][code] + positives[ws, "selected_passage"][code]
            # Even a fully inventoried workshop can have unassessable slots.
            status = ("PRESENT" if observed else "NOT_OBSERVED_IN_COMPLETE_REVIEW"
                      if scope == "complete_workshop" and assessed == 18 else "NOT_ASSESSABLE")
            matrix.append(dict(workshop=ws, code_id=code, status=status,
                               evidence_scope=scope,
                               evidenced_contributions=observed if status != "NOT_ASSESSABLE" else None))

    for ws in BALANCED:
        for model in MODELS:
            n = assessed_counts[ws, model]
            reason = ("operator_binding_unavailable" if ws not in bindings else
                      "complete_workshop_review_unavailable" if coverage.get(ws) != "complete_workshop" else
                      "no_assessable_contributions" if not n else None)
            for code in sorted(codes):
                if codes[code] != "discourse":
                    continue
                positive = profile_codes[ws, model][code]
                profiles.append(dict(workshop=ws, condition=ws[0], model=model, code_id=code, scheduled=6,
                                     assessable=n if reason in (None, "no_assessable_contributions") else None,
                                     coded=positive if not reason else None, proportion=positive / n if n else None,
                                     unavailable_reason=reason))
    return dict(schema_version=1, evidence_class=evidence, independent_unit="workshop",
                code_unit="assessable contribution (multiple codes allowed)", coverage=coverage_rows,
                thematic_matrix=matrix, balanced_cd_discourse_profiles=profiles)


if __name__ == "__main__":
    offline_main(analyze, "Validate and aggregate exploratory qualitative coding offline.")
