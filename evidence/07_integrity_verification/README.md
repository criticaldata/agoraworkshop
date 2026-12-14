# Integrity tooling

Use Node 22 or later: `node evidence/07_integrity_verification/verify.mjs` and `node --test evidence/07_integrity_verification/verify.test.mjs`. No engine dependencies. The manifest indexes the approved derivative files; SHA256SUMS also covers the manifest, while its own identity is bound by Git to avoid recursion. The catalogue/index files do not self-embed digests. A maintainer reviewing an authorized update must update the admission classifications and signed-off evidence statuses; do not simply re-hash an unreviewed tree. No verifier run accesses original archives.
