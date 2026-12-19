# Retained export verification · 2026-12-19 UTC

[EV-026](../../04_phase1a/QUALITATIVE_CORPUS_INTEGRITY_RECEIPT.md) and [EV-027](../../04_phase1a/EXPERIMENTAL_EXPORT_INTEGRITY_RECEIPT.md) remain the source receipts. This method adds executable checks, not another release of those records. The submitted copy matched an existing restricted acquisition by literal SHA-256; it was read in place.

1. Read the ZIP without extraction. Limit compressed size and total decompressed size to 128 MiB, individual members to 16 MiB and count to 2,048. Reject unsafe names, duplicate or case-colliding names, unsupported types, failed CRCs and unlisted members. Recompute file digests before parsing records. Reject duplicate JSON keys.
2. For this handoff profile, require exactly the four arms with three workshops per arm. Each folder has one distinct run, manifest reference and source bundle reference. Validate length, digest, disjoint offset ranges and exact folder coverage. Offsets are internally comparable; the original byte ranges cannot be recut from an encrypted source.
3. Join each invocation to its own workshop, participant, model and configuration. Check navigation counts, distinct call and artifact references, nonnegative integer token counters, request interval order and the single-success, first-attempt profile. Other histories are outside this profile, not evidence that retries never occurred.
4. Require six rounds per participant and the prescribed checkpoint and report operations. Validate record ownership, visibility and the digest of JSON-encoded text, not trimmed text. Check references to exported private records, draft-only review parents and revision parents. Public reference targets and actual rendered context are outside this ZIP. The final report operation is not a final report text in this export.

| Recomputed coverage | Count |
|---|---:|
| Members / JSON members / files with checksums | 136 / 134 / 135 |
| Indexed fragments / participant slots | 132 / 36 |
| Initial / post-discussion / post-report checkpoints | 36 / 36 / 18 |
| Drafts / isolated reviews | 6 / 12 |
| Manifest / bundle references | 12 / 12 |

The separate, local cross-index check compares workshop, run and bundle references without joining any text into the qualitative corpus. It is not performed by the single-ZIP CLI. Neither a well-formed hash nor agreement between indexes authenticates missing source bytes, historical model execution or scientific approval.
