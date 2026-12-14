# Evidence access policy

The official repository was verified **public** on 13 December 2026. [ADR-010](../../docs/phase1a/adr/ADR-010-private-repository-review-interface.md) describes the earlier private-repository/public-view arrangement; it is preserved as history, not a current access guarantee. No annotation access assumption is needed: treat every admitted byte as visible to any annotator and any public reader.

- A — reviewed technical documentation. Admitted only when it contains no protected scientific or operational detail.
- B — reviewed structured provenance. Admit aggregate counts, commit references, logical identifiers and the two specifically permitted ciphertext digests. Do not admit per-run/call identifiers, paths, requests, or condition-to-identity mappings.
- C — restricted originals, SQLite, published/unpublished corpus material not expressly cleared here, annotation materials and raw ledgers. Excluded.
- D — ciphertexts/backups. Not committed or linked to a download endpoint. Refer to the institutional custodian by role only.
- E — credentials and key material. Never admitted, even encrypted or in tests.

Security scans are supplementary to the allowlist and human governance review. Release of original evidence requires a separate specific authorization; workspace or GitHub access does not grant it. No annotation software, blind assignments, codebook or permissions were changed.
