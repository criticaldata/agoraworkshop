# Historical evidence archive integration

Baseline: 7b6a4dc73dc2cf386a72c933aff09ae1794ca417, public default branch master as verified at integration. No existing tracked evidence/ catalogue was found; the new tree is an index, not a competing artifact store. Existing ADRs, acceptance matrices, research contracts, schemas, exports and WP01–WP06 are unchanged. The standalone verifier is invoked with Node instead of modifying package scripts.

## Verification and admission

- Stage I and II were read-only. Recomputed byte size and SHA-256 for all 990 manifest-listed files, rechecked the Windows archive and Stage II checksum register and reconciled the protected archive hashes. No original artifacts or per-run/per-invocation identifiers are published.
- The two cohorts share no run or invocation IDs. The Class A/B derivatives expose 55 distinct technical and calibration runs and 1,332 attempts; no new or previously protected scientific outcomes. The 36 repeated attempt appearances and two repeated run appearances remain in custody but are excluded from distinct counts. The 300 unmatched usage IDs are not attempts or cost evidence.
- Repository-safe artifacts: aggregate counts, role-only custody and gap records, logical ciphertext identifiers/hashes and references to source code. Class C originals and ledgers, Class D binaries and Class E credentials are excluded. No permissions changed; public scope was chosen without assuming that annotators cannot read GitHub.
- The default branch is not the separate integrated WP06 implementation; citations are pinned as such. Existing ADR-010's historical private-repository assumption was not silently carried forward.
- Review entrance: [index](../../../evidence/README.md), [admission policy](../../../evidence/00_master_index/EVIDENCE_ACCESS_POLICY.md), [acceptance gates](../../../evidence/07_integrity_verification/VERIFICATION_REPORT.md), [Stage III next step](../../../evidence/06_recovery/stage_iii/README.md).

Outcome: historical technical provenance reconciled with stated bounds. Retained Phase 1A scientific provenance remains BLOCKED_BY_CUSTODIAN_ACCESS. Neither access to protected evidence nor closure of G01–G07/G09–G11 is granted. G08 closes only the exported attempt ledger. Portable independent recovery and human annotation readiness remain unestablished. No model or live provider was invoked.
