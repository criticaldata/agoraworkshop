# Proposed reporting rule for three-speaker uptake networks

Status • for scientific review before unblinding. This proposal does not authorize exclusions, changes to calibration or use of human annotations.

## Reporting question

Describe the observed distribution of accepted incoming links per workshop. Preserve all three roster members, including recipients with zero links. Report ordered contribution pairs once. Separately report temporal opportunities, what each initiator could see, eligible denominators, distinct initiating speakers and contributions, and unresolved decisions. The roster must be complete. A participant with no eligible opportunity needs a separate flag.

| Condition | Output |
|---|---|
| Unknown roster, visibility, unresolved eligibility or disputed acceptance | Withhold point comparison. Give coverage and, if feasible, bounds over jointly admissible graphs, including the possibility of zero edges. |
| Complete, n = 0 | Report zero accepted links. Concentration and adjustment undefined. |
| Complete, n = 1 | Show counts and label the mechanical value of one. Suppress adjustment and comparative interpretation. |
| Complete, n ≥ 2 | Display raw concentration descriptively with counts and exposure. No ranking or inference of preferential influence from concentration alone. |

Two links are the minimum for a potentially informative display. They do not establish stability. Report the distinct-pair correction only as a sensitivity calculation under independent common recipient probabilities. Retain negative estimates.

## Decision on a single cutoff

No universal minimum for comparing latent influence is defensible from these scenarios. For a raw expected bias tolerance of 0.10, independent equal allocation needs ten links and exact pairs need twenty over the evaluated range. Both have RMSE about 0.138 at those examples. Three initiating speakers repeatedly targeting a fixed peer have bias 0.25 for equal repetition even at thirty links. The tolerance is illustrative. The maximum possible index need never occur in that fixed-peer design.

For each candidate 3, 5, 6, 10, 15, 20, 25 and 30 report the number and composition of retained workshops, changes under leave-one-workshop-out, and whether missingness is selective. If a cutoff retains no workshops, report zero coverage and undefined statistics. Use workshops as units. Do not pick a threshold by its effect on results. Keep the six report chains distinct from the public-turn networks. Any cross-workshop comparison requires a separately approved estimand, dependence model, tolerance and missingness policy.

## Review record

Reviewers should record agreement or amendments on the unit, handling of duplicates and ties, exposure, withheld estimates and dependence. Freeze the approved version and revision identifier before access to outcomes. Current status remains PROPOSED.
