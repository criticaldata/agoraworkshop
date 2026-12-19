# Integrity tooling

Use Node 22 or later: `node evidence/07_integrity_verification/verify.mjs` and `node --test evidence/07_integrity_verification/verify.test.mjs`. No engine dependencies. The manifest indexes the approved derivative files; SHA256SUMS also covers the manifest, while its own identity is bound by Git to avoid recursion. The catalogue/index files do not self-embed digests. A maintainer reviewing an authorized update must update the admission classifications and signed-off evidence statuses; do not simply re-hash an unreviewed tree. No verifier run accesses original archives.

The **AGORA Evidence Integrity** workflow runs both commands on Linux and Windows for pushes, pull requests and manual runs. The direct Node commands are the supported offline interface; they do not install packages or contact a provider. The verifier compares catalogue, classification and provenance records against the manifest and checks the literal file bytes. The scoped `/evidence/**` Git attribute keeps those admitted bytes in LF on either platform. If a checkout predates that attribute, use a clean worktree before treating any mismatch as an evidence change. Never regenerate hashes merely to accommodate EOL conversion.

These checks establish repository integrity and consistency of the admitted metadata, not independent authentication of original sources, scientific approval, or permission to access annotation records.

## Offline extension — 2026-12-19 UTC

The [reproduction guide](../06_recovery/stage_iii/REPRODUCIBILITY_GUIDE.md) adds `python -B ops/evidence/test_verify_export.py` to both OS jobs. The Node test suite checks both script digests in EV-035. Only an explicit external input triggers a local export or snapshot inspection. CI uses fictional records and reports that the private verification is not run.
