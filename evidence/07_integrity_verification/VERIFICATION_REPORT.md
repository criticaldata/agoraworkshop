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

# Evidence automation and cross-platform follow-up — 2026-12-17

Starting head: `9e049ed45ffeaa376f6cad51b2a97499d268d9ab`. This preserves both restricted-export aggregate receipts (EV-026, EV-027) and the security fixes already integrated into the evidence branch. The [starting head's Linux CI](https://github.com/criticaldata/agoraworkshop/actions/runs/49987580155/job/154083204782) was green for the 537 general tests, build and production audit; that workflow did not run the standalone evidence checks.

- Windows with `core.autocrlf=true`: the starting head's verifier reported a size mismatch on the provenance CSV, and its standalone suite passed 4/12. A clean checkout of the very same commit using LF passed the verifier and 12/12. The mismatch was checkout byte conversion, not an unexplained difference in the committed archives. A scoped Git attribute now preserves literal LF bytes under `evidence/`; unchanged admitted files were compared against the starting Git blobs, not re-hashed to accept CRLF.
- The strengthened verifier reconciles 27 admitted entries across the catalogue, classification CSV, provenance CSV and manifest. It passed locally on Windows (Node 24.18.0), including 18/18 independent tests: the original 12 and six synthetic cases. The existing 55 historical technical/calibration runs and 1,332 recorded invocations are not combined with records reported in EV-026 or EV-027. The evidence workflow runs both Node commands on Linux and Windows, without installing application dependencies or accessing private sources.
- On the evidence branch, the distinct Phase 1A Markdown traceability issue still reproduces in the general Windows suite: 535/537 with the spec matrix materialized as CRLF. [Portability PR #42](https://github.com/criticaldata/agoraworkshop/pull/42) changes only the test parser and adds an LF/CRLF equivalence regression. It passed 538/538 locally on Windows, without changing the matrix or original assertions. That result is not a pass on this exact evidence branch. No automatic merge or base update was performed.
- On Windows (Node 24.18.0, npm 11.16.0), the evidence branch passed a fresh dependency install, the TypeScript build, the production-only audit (zero reported vulnerabilities), and the offline Phase 0 mock campaign (`ready: true`; Gates 1–3 PASS). None of those checks invoked a live provider.

| Gate | Status | Follow-up disposition |
|---|---|---|
| E1 | PASS | Previously recorded source integrity retained; no original archive accessed or restored in this follow-up. |
| E2 | PASS | Dedicated dependency-free evidence workflow; historical application workflow unchanged. |
| E3 | PASS | All 27 bytes/size and identity records verified locally, including the cross-index provenance checks. |
| E4 | PASS | Source-level claims and export observations remain distinct; full scientific provenance is BLOCKED_BY_CUSTODIAN_ACCESS. |
| E5 | PASS | Admitted derivatives only; checks use read-only repository permissions and no source credentials. |
| E6 | FAIL | Exact-branch general Windows regression still has two known traceability failures pending #42 integration and combined revalidation; standalone evidence and general application tests are reported separately. |
| E7 | PASS | Follow-up is limited to evidence tooling, its checksums, and automation; dependency changes already present on the branch are not modified. |
| E8 | PASS | G01–G11 and receipt IDs unchanged; earlier validation observations retained verbatim. |

The protected source archive and human annotations were not accessed. Evidence CI cannot authenticate original provider execution, scientific approval, the executed plan, or access authorization.

## Stage III local follow-up — 2026-12-19 UTC

Starting point: `99902ba`. This appendix preserves the historical reports above. [Reproduction commands](../06_recovery/stage_iii/REPRODUCIBILITY_GUIDE.md) distinguish public tests from private verification. The earlier evidence checks remain in place. Remote status belongs to each exact GitHub Actions run, not to this pre-push report.

| Gate | Status | Evidence and limit |
|---|---|---|
| E1 | PASS | Private package checksum register and same-host replay independently rechecked; historical sources unmodified. |
| E2 | PASS | Separate evidence namespace, external-input tooling and synthetic workflow. |
| E3 | PASS | 35 registered derivatives reconciled locally; 20 Node tests, including the public script inventory and CLI entry via a directory alias. |
| E4 | PASS | Technical and retained cohorts separate; scientific source verification blocked. |
| E5 | PASS | Public derivative scope only; no restricted inputs in CI. |
| E6 | FAIL | Native Windows regression 535/537: two existing CRLF traceability failures. Build and production audit passed locally. 26 synthetic Python tests do not replace application regression. |
| E7 | PASS | No experimental engine, contract, dependency or annotation change in this follow-up. |
| E8 | PASS | Earlier receipts and gap codes preserved; EV-028 through EV-035 add methods and scoped evidence. |

The local full dependency audit also flagged a development-only Vite finding; this is separate from the zero findings returned by the production-only audit at inspection. No dependency or portability fix is included. E6 requires combined validation on the evidence branch itself.

During this local review the original evidence CLI exited zero without output when invoked through a Windows directory junction. Its entry check now compares resolved filesystem targets. A child-process regression requires JSON on intact inputs and a nonzero exit on a modified fixture. This does not change the unrelated application traceability parser.
