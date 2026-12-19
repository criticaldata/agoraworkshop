# SQLite preservation and integrity · 2026-12-19 UTC

**Unit of analysis:** a database input, not a workshop. A filename extension is insufficient: inspect the SQLite header, record file identity and look for WAL, SHM and rollback journals before reading. Keep originals and companions together. Do not vacuum, repair, checkpoint or change permissions on a source. If an active writer or non-empty WAL is possible, a standalone file copy is insufficient. Use an authorized read-only connection and SQLite backup into an isolated destination, or defer acquisition. Do not infer that a missing WAL was empty.

The Stage III accessible set comprised 57 newly inspected physical inputs, one earlier physical copy and five previous snapshots. Six technical companion files included three empty WALs. No recovery of a non-empty WAL was demonstrated. Three mixed-access stores were excluded from full acquisition. A technical projection does not certify an entire mixed-access database.

| Check | Interpretation |
|---|---|
| Literal SHA-256 on input and snapshot separately | A physical backup can change page layout; differing bytes alone do not establish corruption. |
| Read-only quick_check, integrity_check and foreign_key_check | Both checks must return only ok; no foreign-key rows. This checks declared constraints, not undeclared application relationships. |
| Schema and table counts | Compare tables, indexes, views and triggers, then table counts against the inventory. |
| Stage III logical comparison | Hash ordered schema rows (type, name, table, SQL). Encode rows as compact JSON with explicit null, integer, float-hex, Base64 blob or text tags. Sort binary row digests and hash their concatenation, retaining multiplicity. This is a derived fingerprint, not the historical manifest algorithm. |

The original logical comparison reported 63 matching pairs (PREVIOUSLY_REPORTED). The independent replay rechecked physical identities, table names, counts and SQLite pragmas, not every typed fingerprint. The public snapshot command is narrower still: it checks a static isolated input with no sidecars, no source writes and no table contents in the output. Do not use it on live databases. None of these inputs authenticates the protected pilot database.
