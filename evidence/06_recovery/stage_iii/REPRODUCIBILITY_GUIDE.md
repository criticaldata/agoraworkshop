# Offline reproduction · 2026-12-19 UTC

Use Node 22+ and Python 3.12 with SQLite support from the repository root. No application installation is needed for these commands.

```sh
node evidence/07_integrity_verification/verify.mjs
node --test evidence/07_integrity_verification/verify.test.mjs
python -B ops/evidence/test_verify_export.py
```

Expect 35 admitted derivatives, 55 historical technical/calibration runs, 1,332 attempts, the custody blocker, 20 Node tests and 26 Python tests. Require the JSON summary as well as exit zero. The two published Python scripts are bound by one [tool inventory](../../07_integrity_verification/OFFLINE_TOOLS.json). The Node tests verify their literal bytes. Keep LF as checked out by Git. Python tests generate a complete fictional export in memory and disposable local fixtures. Public CI does **not** verify restricted sources.

## Authorized offline use only

Use the original external file or an approved static snapshot. Do not place inputs or outputs in any Git checkout. Run only in an authorized, isolated local environment. Replace the placeholders with appropriate external paths; do not paste paths or diagnostics into public logs.

```sh
python -B ops/evidence/verify_export.py export "<external-export>"
python -B ops/evidence/verify_export.py snapshot "<external-static-snapshot>"
```

Exit 0 reports the selected scope and aggregate counts only; 1 means rejected or unavailable; 2 means invalid usage. No input is fetched, extracted or restored. A missing input is never a pass. Retain results under the applicable custody rules. A failure may indicate an unsupported profile rather than corruption. See [coverage](EXPERIMENTAL_EXPORT_VERIFICATION.md) and [snapshot limits](SQLITE_INTEGRITY_METHODOLOGY.md).

The broader local acquisition replay also required private acquisition registers, source copies and snapshots. It is not bundled here. No command in this guide reruns the experiment.
