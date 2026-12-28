"""Offline Phase 1A invocation analysis (stdlib only).

Run: python -B operational.py normalized.json > derived.json
The input is a normalized JSON export, not a raw engine ledger. An authorized
exporter must select the retained run IDs, verify deployment bindings against
operator evidence, and map ledger fields to this v1 contract:

  schema_version: 1; evidence_class: SYNTHETIC_VALIDATION or
    RECOMPUTED_FROM_PRIMARY_DATA; operator_metadata: see operator_bindings();
  supplemental_runs: [{run_id, parent_workshop, stages: [REPORT_DRAFT, ...]}]
    (same parent role/deployment bindings; report-only, budget may differ);
  attempts: [{run_id, slot: P1..P3, stage, round: 1..6 or null,
    deployment_id, attempt: 1-based, outcome, [latency_ms, input_tokens,
    output_tokens, total_tokens, response_chars, completed, output_ceiling,
    max_output_tokens]}]. Optional measurements may be null. `round` is set
    only for PUBLIC. Report stages are REPORT_DRAFT, REPORT_REVIEW_1,
    REPORT_REVIEW_2 and REPORT_REVISION. Other stages are T0, T6 and TR.

No raw content/IDs are emitted. Invocation measures include failed attempts
and retries where observed; response length uses exporter-defined Unicode
code points, never a token proxy. `completed` and `output_ceiling` are
normalized provider evidence, not inferred from delivery or string lengths.
The exporter must provide complete sequences for observed operations. A
`complete_sum` requires every scheduled operation in the stratum to have
records and every attempt to be metered for that measure; `observed_sum`
is not a full workshop total when either coverage or metering is incomplete.
"""

import argparse
from collections import Counter, defaultdict
import json
import math
import re
import statistics


SLOTS = ("P1", "P2", "P3")
MODELS = ("Gemma", "Gemini", "Qwen")
WORKSHOPS = tuple(f"{condition}{i}" for condition in "ABCD" for i in range(1, 4))
BALANCED = WORKSHOPS[6:]
REPORT = ("REPORT_DRAFT", "REPORT_REVIEW_1", "REPORT_REVIEW_2", "REPORT_REVISION")
DELIVERED = ("delivered_response", "delivered_abstention", "delivered_refusal")
TECHNICAL = ("timeout", "provider_error", "invalid_response", "rate_limit")
OUTCOMES = (*DELIVERED, *TECHNICAL, "cancelled")
MEASURES = ("latency_ms", "input_tokens", "output_tokens", "total_tokens",
            "response_chars", "completed", "output_ceiling", "max_output_tokens")
TOKEN_MEASURES = ("input_tokens", "output_tokens", "total_tokens")


def require(ok, field):
    if not ok:
        # Only static schema locations belong here, never source values.
        raise ValueError(f"Invalid or inconsistent {field}")


def obj(value, fields, field, optional=()):
    required = set(fields.split())
    require(isinstance(value, dict) and required <= value.keys()
            and value.keys() <= required.union(optional), field)
    return value


def rows(value, field):
    require(isinstance(value, list), field)
    return value


def token(value, field):
    require(isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}", value)), field)
    return value


def version(value):
    require(type(value) is int and value == 1, "schema_version")


def operator_bindings(metadata):
    """Validate normalized metadata. `verified` is an exporter attestation.

    operator_metadata = {verified: true, deployments: [{deployment_id,
      model_family: Gemma/Gemini/Qwen}], workshops: [{workshop: A1..D3,
      run_id, slots: {P1: deployment_id, P2: ..., P3: ...},
      report_roles: {writer: slot, reviewer_1: slot, reviewer_2: slot} or null}]}
    Exact IDs are opaque and case-sensitive; they must identify deployed
    configurations, not merely model aliases. No proposed configuration or
    role rotation is used to fill a missing binding.
    """
    meta = obj(metadata, "verified deployments workshops", "operator_metadata")
    require(meta["verified"] is True, "operator_metadata verification")
    deployments = {}
    for row in rows(meta["deployments"], "deployments"):
        obj(row, "deployment_id model_family", "deployment")
        dep = token(row["deployment_id"], "deployment_id")
        require(dep not in deployments and row["model_family"] in MODELS, "deployment binding")
        deployments[dep] = row["model_family"]

    workshops, runs = {}, set()
    for row in rows(meta["workshops"], "workshops"):
        obj(row, "workshop run_id slots report_roles", "workshop metadata")
        ws = row["workshop"]
        run = token(row["run_id"], "retained run_id")
        require(ws in WORKSHOPS and ws not in workshops and run not in runs, "retained workshop lineage")
        slots = obj(row["slots"], "P1 P2 P3", "participant slots")
        bindings = {slot: token(slots[slot], "slot deployment_id") for slot in SLOTS}
        require(all(dep in deployments for dep in bindings.values()), "slot deployment binding")
        families = {slot: deployments[dep] for slot, dep in bindings.items()}
        expected = ("Gemma",) * 3 if ws[0] in "AB" else MODELS
        require(Counter(families.values()) == Counter(expected), "condition model composition")
        roles = row["report_roles"]
        if ws[0] in "BD":
            obj(roles, "writer reviewer_1 reviewer_2", "report roles")
            require(all(slot in SLOTS for slot in roles.values()) and len(set(roles.values())) == 3,
                    "report role allocation")
        else:
            require(roles is None, "report roles in no-report condition")
        workshops[ws] = (run, bindings, families, roles)
        runs.add(run)
    return workshops


def require_consistent_cd_deployments(workshops):
    by_family = defaultdict(set)
    for ws in BALANCED:
        if ws in workshops:
            _, slots, families, _ = workshops[ws]
            for slot in SLOTS:
                by_family[families[slot]].add(slots[slot])
    require(all(len(ids) == 1 for ids in by_family.values()), "mixed deployments within a C/D model arm")


def _operations(roles):
    for stage in ("T0", "PUBLIC", "T6", *REPORT, "TR"):
        if stage in REPORT:
            if roles is not None:
                role = {"REPORT_REVIEW_1": "reviewer_1", "REPORT_REVIEW_2": "reviewer_2"}.get(stage, "writer")
                yield stage, None, roles[role]
        elif stage != "TR" or roles is not None:
            for round_ in (range(1, 7) if stage == "PUBLIC" else (None,)):
                for slot in SLOTS:
                    yield stage, round_, slot


def _describe(values, expected):
    n = len(values)
    missing = {"n": n, "missing": expected - n}
    if not n:
        return dict(missing, min=None, q1=None, median=None, q3=None, iqr=None, max=None)
    q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive") if n > 1 else values * 3
    return dict(missing, min=min(values), q1=q1, median=statistics.median(values),
                q3=q3, iqr=q3 - q1, max=max(values))


def _measurements(row):
    values = {metric: row.get(metric) for metric in MEASURES}
    for metric, value in values.items():
        if value is None:
            continue
        if metric in ("completed", "output_ceiling"):
            require(type(value) is bool, metric)
        elif metric == "latency_ms":
            require(type(value) in (int, float) and 0 <= value <= 1e15 and math.isfinite(value), metric)
        else:
            require(type(value) is int and 0 <= value <= 2**53 - 1, metric)
    input_, output, total = (values[key] for key in TOKEN_MEASURES)
    if input_ is not None and output is not None:
        require(total is None or total >= input_ + output, "total_tokens")
        # Preserve explicit provider totals (which can include additional usage).
        if total is None:
            values["total_tokens"] = input_ + output
    if total is not None:
        require(all(x is None or x <= total for x in (input_, output)), "total_tokens")
    require(not (values["completed"] is True and values["output_ceiling"] is True),
            "completion versus output ceiling")
    return values


def _rate(n, d):
    return {"numerator": n, "denominator": d, "rate": n / d if d else None}


def _binary(values, measure):
    known = [value[measure] for value in values if value[measure] is not None]
    return dict(_rate(sum(known), len(known)), missing=len(values) - len(known))


def _summarize(opportunities):
    chains = [chain for chain in opportunities if chain]
    attempts = [attempt for chain in chains for attempt in chain]
    terminal = Counter(chain[-1][0] for chain in chains)
    try_outcomes = Counter(outcome for outcome, _ in attempts)
    observed, scheduled = len(chains), len(opportunities)
    delivered = sum(terminal[outcome] for outcome in DELIVERED)
    metrics = {}
    for measure in MEASURES:
        if measure in ("completed", "output_ceiling"):
            metrics[measure] = _binary([values for _, values in attempts], measure)
            continue
        values = [values[measure] for _, values in attempts if values[measure] is not None]
        metrics[measure] = _describe(values, len(attempts))
        if measure in TOKEN_MEASURES:
            observed_sum = sum(values) if values else None
            metrics[measure].update(observed_sum=observed_sum,
                                    complete_sum=observed_sum if observed == scheduled and len(values) == len(attempts) else None)
    return dict(scheduled=scheduled, observed_opportunities=observed, unobserved=scheduled - observed,
                attempts=len(attempts), retry_attempts=len(attempts) - observed,
                recovered_observed=sum(len(chain) > 1 and chain[-1][0] in DELIVERED for chain in chains),
                terminal_outcomes={**{key: terminal[key] for key in OUTCOMES}, "unobserved": scheduled - observed},
                attempt_outcomes={key: try_outcomes[key] for key in OUTCOMES},
                response_availability=_rate(delivered, observed),
                response_availability_bounds_on_schedule={"lower": delivered / scheduled if scheduled else None,
                                                          "upper": (delivered + scheduled - observed) / scheduled
                                                          if scheduled else None},
                terminal_completion=_binary([chain[-1][1] for chain in chains], "completed"),
                terminal_output_ceiling=_binary([chain[-1][1] for chain in chains], "output_ceiling"),
                technical_failure=_rate(sum(try_outcomes[key] for key in TECHNICAL), len(attempts)),
                terminal_technical_failure=_rate(sum(terminal[key] for key in TECHNICAL), observed),
                retry=_rate(sum(len(chain) > 1 for chain in chains), observed), metrics=metrics)


def analyze(document):
    """Return workshop-first aggregates from a normalized, offline export."""
    obj(document, "schema_version evidence_class operator_metadata supplemental_runs attempts", "document")
    version(document["schema_version"])
    evidence = document["evidence_class"]
    require(evidence in ("SYNTHETIC_VALIDATION", "RECOMPUTED_FROM_PRIMARY_DATA"), "evidence_class")
    workshops = operator_bindings(document["operator_metadata"])
    require(all(ws in workshops for ws in BALANCED), "balanced C/D workshop metadata")
    require_consistent_cd_deployments(workshops)

    bindings, index = {}, {}
    for ws in sorted(workshops):
        run, slots, families, roles = workshops[ws]
        bindings[run] = ws, slots, families, "primary", None
        for stage, round_, slot in _operations(roles):
            index[run, stage, round_, slot] = {}
    supplemental_counts, supplemental = Counter(), {}
    for row in rows(document["supplemental_runs"], "supplemental_runs"):
        obj(row, "run_id parent_workshop stages", "supplemental lineage")
        run, ws = token(row["run_id"], "supplemental run_id"), row["parent_workshop"]
        require(ws in WORKSHOPS and ws in workshops and ws[0] in "BD" and run not in bindings
                and run not in supplemental,
                "supplemental parent or run identity")
        stages = rows(row["stages"], "supplemental stages")
        require(stages and all(stage in REPORT for stage in stages) and len(set(stages)) == len(stages),
                "supplemental report stages")
        supplemental[run] = ws, stages
    for run, (ws, stages) in sorted(supplemental.items()):
        _, slots, families, roles = workshops[ws]
        supplemental_counts[ws] += 1
        bindings[run] = ws, slots, families, "supplemental", supplemental_counts[ws]
        for stage, round_, slot in _operations(roles):
            if stage in stages:
                index[run, stage, round_, slot] = {}

    for row in rows(document["attempts"], "attempts"):
        obj(row, "run_id stage round slot deployment_id attempt outcome", "attempt", MEASURES)
        run, stage, round_, slot = row["run_id"], row["stage"], row["round"], row["slot"]
        require(isinstance(run, str) and isinstance(stage, str) and slot in SLOTS
                and (round_ is None or type(round_) is int), "attempt operation")
        key = run, stage, round_, slot
        require(key in index, "attempt outside retained or linked schedule")
        require(row["deployment_id"] == bindings[run][1][slot], "attempt deployment versus operator binding")
        attempt, outcome = row["attempt"], row["outcome"]
        require(type(attempt) is int and attempt >= 1 and attempt not in index[key] and outcome in OUTCOMES,
                "attempt index or outcome")
        index[key][attempt] = outcome, _measurements(row)

    grouped, by_outcome, exposure, cumulative = defaultdict(list), defaultdict(list), Counter(), defaultdict(list)
    for (run, stage, round_, slot), records in index.items():
        ws, _, families, lineage, chain_number = bindings[run]
        model = families[slot]
        require(sorted(records) == list(range(1, len(records) + 1)), "attempt sequence")
        chain = [records[i] for i in sorted(records)]
        require(all(outcome in TECHNICAL for outcome, _ in chain[:-1]), "retry after terminal nontechnical outcome")
        for level in ((stage, round_), (stage, None)) if round_ is not None else ((stage, None),):
            for group_model in (model, None):
                key = lineage, ws, chain_number, group_model, *level
                grouped[key].append(chain)
                for outcome, values in chain:
                    by_outcome[key + (outcome,)].append(values)
        for group_model in (model, None):
            grouped[lineage, ws, chain_number, group_model, None, None].append(chain)
            for outcome, values in chain:
                by_outcome[lineage, ws, chain_number, group_model, None, None, outcome].append(values)
        for endpoint in range(round_, 7) if round_ is not None else ():
            for group_model in (model, None):
                cumulative[ws, group_model, endpoint].append(chain)
        exposure[lineage, ws, chain_number, model, slot, stage, round_, "scheduled"] += 1
        if chain:
            exposure[lineage, ws, chain_number, model, slot, stage, round_, "observed"] += 1
            if chain[-1][0] in DELIVERED:
                exposure[lineage, ws, chain_number, model, slot, stage, round_, "delivered"] += 1

    def summarize_group(key):
        lineage, ws, chain, model, stage, round_ = key
        return dict(workshop=ws, condition=ws[0], supplemental_chain=chain, model=model, stage=stage,
                    round=round_, **_summarize(grouped[key]))

    strata = {lineage: [summarize_group(key) for key in grouped if key[0] == lineage]
              for lineage in ("primary", "supplemental")}
    outcome_strata = {lineage: [] for lineage in strata}
    for (lineage, ws, chain, model, stage, round_, outcome), values in by_outcome.items():
        stats = _summarize([[(outcome, value)] for value in values])["metrics"]
        for metric in TOKEN_MEASURES:
            stats[metric].pop("complete_sum")
        outcome_strata[lineage].append(dict(workshop=ws, condition=ws[0], supplemental_chain=chain,
                                          model=model, stage=stage, round=round_, outcome=outcome,
                                          attempts=len(values), metrics=stats))
    exposure_rows = {lineage: [] for lineage in strata}
    for key, n in exposure.items():
        lineage, ws, chain, model, slot, stage, round_, measure = key
        if measure == "scheduled":
            exposure_rows[lineage].append(dict(workshop=ws, condition=ws[0], supplemental_chain=chain,
                                              model=model, slot=slot, stage=stage, round=round_, scheduled=n,
                                              observed=exposure[key[:-1] + ("observed",)],
                                              delivered=exposure[key[:-1] + ("delivered",)]))

    # Workshop medians and rates, never individual calls as independent replicates.
    comparison = [summarize_group(("primary", ws, None, model, "PUBLIC", None))
                  for ws in BALANCED for model in MODELS]
    across = {}
    for model in MODELS:
        selected = [row for row in comparison if row["model"] == model]
        measurements = {measure: [row["metrics"][measure].get("median", row["metrics"][measure].get("rate"))
                                  for row in selected] for measure in MEASURES}
        measurements.update({key: [row[key]["rate"] for row in selected]
                             for key in ("response_availability", "technical_failure", "retry")})
        across[model] = {key: _describe([v for v in values if v is not None], len(BALANCED))
                         for key, values in measurements.items()}
    running = []
    for (ws, model, round_), chains in cumulative.items():
        summary = _summarize(chains)
        running.append(dict(workshop=ws, model=model, through_round=round_, scheduled=summary["scheduled"],
                            unobserved=summary["unobserved"], attempts=summary["attempts"],
                            tokens={key: summary["metrics"][key] for key in TOKEN_MEASURES}))
    return dict(schema_version=1, evidence_class=evidence, independent_unit="workshop",
                primary=strata["primary"], supplemental=strata["supplemental"],
                outcome_strata=outcome_strata, exposure=exposure_rows,
                cumulative_primary_public_tokens=running,
                balanced_cd_public=dict(workshops=list(BALANCED), scheduled_per_model=36,
                                        by_workshop=comparison, across_workshops=across))


def _unique_pairs(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON object keys")
    return result


def offline_main(analyzer, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("input", help="local normalized JSON file")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as source:
            result = analyzer(json.load(source, object_pairs_hook=_unique_pairs))
    except (OSError, ValueError, RecursionError):
        parser.exit(2, "Analysis refused: unreadable input or invalid/inconsistent v1 schema.\n")
    print(json.dumps(result, ensure_ascii=True, sort_keys=True, allow_nan=False, indent=2))


if __name__ == "__main__":
    offline_main(analyze, "Derive Phase 1A operational summaries offline.")
