# WP06 synthetic compatibility check

Use only invented fixtures. This opt-in module has no production entry point,
file reader, environment lookup, network client, importer or visualization.
It does not authorize releases, migrate annotations or implement official scoring.

The public historical code at `2ad3d49` exported a `{ codebook, codebook_hash }`
pair. Its v1 annotation object referenced the codebook by hash, without a
separate version field. This exercise keeps that shape inside a **new synthetic
envelope**. It does not load the historical checkout. Passing a fixture proves
neither compatibility with a production export nor scientific validity.

## Run offline

With the project dependencies already installed, from the repository root:

```sh
node node_modules/vitest/vitest.mjs run tests/phase1aWp06Synthetic.test.ts --no-cache
node node_modules/typescript/bin/tsc --ignoreConfig --noEmit --strict --noUncheckedIndexedAccess --skipLibCheck --target ES2023 --module NodeNext --types node tools/wp06-synthetic/archive.ts tests/phase1aWp06Synthetic.test.ts
```

The existing Vitest test glob picks up this suite in CI. The test builds
cloud-kite examples in memory and mocks the filesystem input modules. No
external fixture directory, service, secret, approval record or Git history
is needed. The explicit type check covers files outside the application build.

## Inputs and trust

`archive.ts` exposes two functions. Both require caller-provided `SyntheticPins`.
There are **no default trusted versions**, including historical ones.

- `auditSyntheticBatch(rawArchives, pins)` returns one aggregate diagnostic per
  archive, in order. An invalid member throws before any output is returned.
- `replaySyntheticExport(rawArchive, pins)` takes a single archived fixture
  and a single archive pin. After the same checks it returns the exact original
  annotations JSON string, including whitespace and escapes. This **contains
  payload text**; do not treat replay as a sanitized summary.

Supply `pins.codebooks` as unique `{ version, codebook_hash }` pairs and
`pins.archive_hashes` as the exact ordered list of SHA-256 digests of the raw
UTF-8 archive strings. All digests use `sha256:` and 64 lowercase hex digits.
Keep these pins independent of the inputs. The test has a frozen archive
pin; its separate re-sealing helper deliberately exercises inner negative
cases. Recomputing trust from received data would defeat the outer check.
Hashes check identity against pins, not authorship or approval.

Each raw archive is JSON with exactly these fields:

- `schema_version: "synthetic-wp06-archive-v1"` and mandatory `codebook_version`.
- `codebook_export`: the historical pair with an invented draft codebook.
  The embedded version must match the archive and select one pin. The full
  codebook's repository `configHash` must equal that pin, the exported hash
  and the annotation hash reference. Object key order is immaterial here;
  array order matters. No version fallback, alias or mixed-version batch.
- `evidence`: an invented `run_id`, nonempty `public` array and `final_report`.
  Each target contains only `artifact_id` and `content`. This projection is
  **not** a historical evidence bundle. Its own `configHash` binds the v1
  `evidence_hash`; the two unit keys must also match.
- `annotations_json`: original `wp06-report-annotations-v1` JSON text with
  at least two declared toy coders and an empty adjudication list.

Use the inline `fixture` builder in the test for the complete example. Version
tags and identifiers are limited to the `toy-` namespace. Unknown fields,
duplicate keys (including escaped aliases), duplicate units, duplicate
ratings and undeclared references fail closed. Supply original strings:
duplicate properties cannot be recovered from previously parsed objects.

## Reading the diagnostics

- Origins and public judgments use public targets only; other judgments use
  the chart (final target). Spans are exact, nonempty JavaScript UTF-16
  slices `[start, end)` with intact surrogate pairs. Assessable labels require
  complete target review. Positive labels need spans; absence still needs a
  rationale. Missing evidence is never filled in as absence.
- Preservation is applicable only when that coder marked the same item's
  public dissent `PRESENT`. An explicit `ABSENT` creates a structural blank;
  a `NOT_ASSESSABLE` or missing parent blocks the cell. A spanless historical
  `NOT_ASSESSABLE` placeholder with a recorded nonpositive parent is preserved
  and counted separately as a **subset** of those excluded cells. Applicable
  omissions and explicit unassessable judgments have distinct counts.
- The eligibility denominator is withheld for draft inventories or unresolved
  parents. Zero is reported with `ZERO_DENOMINATOR`, not as perfect preservation.
  No retention or preservation score is returned.
- Nominal agreement pools within-item pairs. Alpha weights ordered disagreements
  by `1 / (m - 1)` for an item with `m` assessable judgments; singletons are
  excluded from both observed and expected disagreement. With no pairs or no
  label variation, alpha is null with a reason. It is a fixture diagnostic,
  not a threshold or evidence of independent judgment.

Summaries and validation messages omit supplied text, identifiers and digests.
This is not a content scrubber: a toy prefix cannot prove that prose is invented.
Do not supply private inputs. Neither completeness outside the supplied targets,
semantic correctness nor human independence is verified.
