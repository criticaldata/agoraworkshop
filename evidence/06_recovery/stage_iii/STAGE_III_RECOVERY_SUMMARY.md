# Stage III | Recovery summary · 2026-12-19 UTC

**The retained handoffs reconcile at export level. Original scientific execution is not authenticated.** This appendix describes a secondary check of the preservation package, not a new acquisition from an inference service. All results below refer to the private inspection; public CI cannot reproduce them without the sources.

| Source and unit | Check and result | Status at this layer |
|---|---|---|
| Stage I and II controls | Earlier inventories distinguish 299 remote acquisitions, five technical snapshots and a later calibration ledger. Their original reports remain historical records. | PREVIOUSLY_REPORTED |
| Stage III preserved paths | Rehashed 5,453 copies (1,007,807,838 bytes); 2,768 distinct SHA-256 values. The full package register passed 5,651 checks including derived files and its manifest. | INDEPENDENTLY_VERIFIED |
| Remote acquisition records | 314 archived paths: 299 matched earlier references, 15 additional paths. This comparison does not infer new experiments. | INDEPENDENTLY_VERIFIED |
| Accessible database inputs | 63 inputs, 60 distinct physical digests. The same-host isolated restore checked each input and corresponding snapshot against expected tables and counts. | INDEPENDENTLY_VERIFIED |
| Protected database references | 13 distinct digest references in backup metadata, not 13 inspected databases. | INDEPENDENTLY_VERIFIED for the reference count only |
| Retained export | Recounted 12 workshops, 330 unique invocations. All 12 workshop/run/bundle-reference joins agree across the two handoff indexes. | INDEPENDENTLY_VERIFIED for export consistency |
| Interrupted history | Two distinct earlier bundle references link to continuation entries and differ from the retained reference. | PARTIALLY_VERIFIED |
| Primary database, bundles, execution approval and amendment | No custodian-side plaintext verification in this audit. | BLOCKED_BY_CUSTODIAN_ACCESS |

## Denominators

The frozen technical baseline remains 35 technical runs plus 20 calibration runs, with 832 + 500 attempts. The original calibration comparison found 400 direct invocation joins among 700 usage rows. The later technical projection accounts for the other 300 through 200 position and 100 ballot records. These are usage links, not additional attempts. Only the exported-attempt scope of G08 is resolved. Do not combine these totals with the retained ledger, superseded attempts or the separate amendment.

Repeated locations, snapshots, matching copies and multiple references to one source are not independent observations. An independent implementation on the same host is not an independent custodian or off-site restore. See [claim-level evidence](PEER_REVIEW_EVIDENCE_MATRIX.md).
