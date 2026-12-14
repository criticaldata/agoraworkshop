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

# Follow-up validation and dependency security

Reviewed on 13 December 2026 (America/Guayaquil). This addendum does not supersede or erase the integration-time record above. Audited PR head: 68f3f911a52afed7af3bce4e8cbc5d7427226972. Unchanged public master baseline: 7b6a4dc73dc2cf386a72c933aff09ae1794ca417.

- [PR Linux job](https://github.com/criticaldata/agoraworkshop/actions/runs/49214721719/job/151402367920): 537/537 tests in 48 files; TypeScript build and configured whitespace step passed. The job failed at the production audit. GitHub's whitespace step runs plain git diff --check; the integration separately checked the staged patch.
- The Linux workflow runs npm test (Vitest), not the Node evidence verifier or the separate Node test file. No step in that job exercised the twelve standalone evidence tests. Local Windows: standalone verifier and 12/12 Node tests passed.
- Windows CRLF checkout: 535/537 full-suite tests passed; the two failures reproduced in tests/specTraceability.test.ts (2/4). The parser splits on LF but its anchored row regex leaves the carriage return unmatched. With only the checkout representation of the exact same indexed matrix converted to LF, all four focused assertions passed. The source bytes as committed and the test assertions were not changed. Linux's full-suite pass does not establish Windows CRLF portability.
- Independently auditing the unchanged master lockfile returns the same two high-severity advisories as PR #29: body-parser 2.3.0 under Express 5.2.1 ([GHSA-27r3-jxmh-p828](https://github.com/advisories/GHSA-27r3-jxmh-p828)), and zod 4.4.3 ([GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5)). The evidence PR does not change dependency resolution. Remediation is tracked in [separate dependency-only PR #30](https://github.com/criticaldata/agoraworkshop/pull/30).

| Gate | Status | Follow-up disposition |
|---|---|---|
| E1 | PASS | Original recovery evidence not changed; the existing reconciliation remains in force. |
| E2 | PASS | Same catalogue architecture; verification documentation and its checksums only. |
| E3 | PASS | Updated report digest reconciled with the existing manifest and checksum machinery. |
| E4 | PASS | Historical technical calibration remains separate; pilot still BLOCKED_BY_CUSTODIAN_ACCESS. |
| E5 | PASS | No protected disclosure; dependency advisories are carried as a distinct maintenance blocker. |
| E6 | FAIL | Linux application tests passed and local evidence tests passed, but production audit is red on this base and native CRLF failures persist. Remote standalone-verifier coverage is not claimed. |
| E7 | PASS | No application, protocol, prompt, dependency, model binding, or annotation changes in the evidence PR. |
| E8 | PASS | Existing traceability and open scientific gaps remain unchanged. |

Do not treat a green audit on a separate branch as a green audit on this PR. Re-run after the security fix is integrated into the shared base. Protected November recovery, annotation access, and scientific approval are not part of this follow-up.
