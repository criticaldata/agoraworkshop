# WP06 · Denominator policy for review

**Prospective, synthetic only. Not an eligibility rule.** The transformation is a proposed source layer for the two-reader view. No human results, codebook edits, assignments or production imports.

## Which quantity is being counted?

| Quantity per construct and ordered reader pair | Definition | Missing or conditional cases |
|---|---|---|
| Planned units U | Every distinct workshop × proposition on the complete roster | Include units with no ratings. Record workshops with zero units separately. |
| Original slots 2U | Two independent planned responses per unit | Count even absent submissions. Never use the number returned as the planned denominator. |
| Reader-level counts | For each reader, structural + blocked + missing + nonassessable + assessable = U | Report all five counts, treating absent counter entries as zero. Response presence is distinct from applicability. |
| Applicable pairs E | U minus unanimously structural or design-inapplicable pairs, only after resolution | Unknown or disputed parent: withhold the construct view, E and N. Do not silently drop units. |
| Analysis denominator N | Pairs with two independent assessable labels | N=0 means no estimate. Original slots, applicable pairs and paired observations are not interchangeable. |
| Pair exclusion | (E−N)/E | Null when E=0. Neither reader-specific failure rate nor calibration exclusion. |
| Contributing workshops | Workshops with at least one assessable pair | Preserve counts for all planned workshops, even empty ones. Do not interpret items as independent workshops. |

Example: four units, one structural, one missing, one nonassessable and one paired → U=4, original slots=8, E=3, N=1, pair exclusion=2/3. A return with no rows and an absent return can produce the same N but must have different submission flags.

## Boundaries of the comparison

- **Frozen reference:** `2ad3d49398b54c82d8b2009f4b8c2641e1e5aac6`, `src/phase1a/wp06/{reliability,annotations,codebook}.ts`. Original labels determine nominal agreement, not adjudicated labels. The report-level preservation metric uses *resolved* dissent; it is not the reliability analysis. The historical reliability function does not derive reader-specific structural reasons. A recorded legacy placeholder is a raw NOT_ASSESSABLE there. Zero pairs and constant labels have undefined alpha for different reasons.
- **#43:** `6e2d181`, `tools/wp06-synthetic/archive.ts`. The prerequisite is read on the same reader and unit; a spanless placeholder may be structural or blocked. Unresolved parents prevent a preservation eligibility denominator. Its archive contract requires a report and rejects adjudications.
- **#45:** `1e4c515`, `tools/wp06_diagnostics/{pair_view,agreement}.py`. Takes preclassified states. Pair precedence structural, missing, nonassessable, paired. Masks both labels only in the paired view. A caller passing structural on just one side directly to derive would obtain structural; the new upstream proposal stops disputed prerequisites first.
- **Proposed:** require an explicit design roster, availability declarations and pre-adjudication data. A no-report condition is structural for report constructs only. Do not classify an unavailable report in a report-enabled condition as structural; validate evidence upstream. Stop on mixed adjudication, unknown inventory or conflicting identifiers. Keep disputed and unresolved observations in the ledger.
- **Unchanged criteria:** #45 documents nominal alpha ≥0.80, observed agreement ≥0.85, ≥30 assessable pairs, ≤10% missing or nonassessable under the original calibration rules. This tool does not implement, recompute or reinterpret eligibility. Neither AC1 nor a pairwise rate replaces those rules.

Scientific leads must approve the inventory, handling of disputed prerequisites, applicability of historical placeholders and analysis populations before any real-data use. Adjudication must never be allowed to manufacture independent agreement.
