# V5: audit interface for controlled records

`scripts/recovered_evidence.py` validates a checksum-indexed, restricted handoff against the V4 verifier contract. Import `audit(controlled_handoff, controlled_primary_directory)` in an authorized offline workspace. It returns the invocation ledger joined to the workshop-local participant/configuration records, stage links, recomputed slot map, source-index audit and verified packaged hashes. No corpus or generated result is included here. Do not write the returned objects inside Git; they can carry private content and identifiers. Use fictional data for tests.

- Indexed slice lengths and hashes are checked against packaged bytes, with nonoverlapping byte ranges. Agreement between two indices about an upstream digest is not a direct rehash of that upstream file.
- Stage joins use run, operation, executed role and recorded chronology, not raw-response equality. Context IDs are checked for local chronology and isolated draft-only reviews; recorded digests/references do not reproduce the serialized request or establish end-to-end visibility.
- Duration is end minus start from recorded requests, not provider-only inference latency, concurrency-adjusted wall time, full-campaign reliability or financial cost. Descriptives use linear quantiles, separate missing usage from zero and preserve the retained-only scope.
- Report roles are taken from the indexed records and matched to executed calls. A structurally absent report has no draft/review/revision or post-report checkpoint. Joins do not adjudicate semantic retention, position change, influence or consensus.

Run `python -B -m unittest discover -s AGORA_WORKSHOP_ANALYSIS/scripts -p "test*.py"`. The analysis-only bundle does not revise the engine, calibration, scientific protocol or prior V4 outputs.
