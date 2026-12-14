# Verification report and acceptance gates

| Gate | Status | Scope |
|---|---|---|
| E1 | PASS | Re-read 990 sealed source members, Stage I outer archive, Stage II checksum register; recomputed linked original hashes on selected data; zero source writes. |
| E2 | PASS | Isolated evidence catalogue and integration ADR-style note; no replacement for existing project acceptance instruments. |
| E3 | PASS | Generated catalogue, provenance manifest and SHA-256 references for payload artifacts; hash-control files self-excluded as documented. |
| E4 | PASS | Calibration not November; protected plan fields null, ciphertext only and G01–G11 preserved. |
| E5 | PASS | Public A/B-only derivative allowlist; no original ledgers, payloads, ciphertext binaries, secrets, addresses or annotation material. |
| E6 | FAIL | New verifier and tests pass; TypeScript build and mock CLI validation pass. Baseline Windows suite has two pre-existing CRLF-sensitive failures in tests/specTraceability.test.ts, 535/537. Existing tests are unmodified. |
| E7 | PASS | Only evidence tree and integration note; no implementation or frozen contract changes. |
| E8 | PASS | WP01–WP06, ADR, specs and test paths mapped; historical/observed/unknown distinguished. |

The mock CLI check is an offline synthetic baseline, rerun and fault-validation package, not historical acquisition. Production dependency audit retains the two existing high advisories for the unchanged base. No software upgrades were made in this integration.
