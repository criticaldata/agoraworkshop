# AGORA Workshop scientific analysis

**Primary corpus V4:** The [offline verification interface](V4_PRIMARY_CORPUS.md) is public; the corpus, analytical datasets, case excerpts and empirical figures produced by it are restricted and not part of this repository.

**November 15 source-grounded V3:** [secondary-evidence boundary](09_PUBLICATION_INTEGRATION/V3_SECONDARY_EVIDENCE_BOUNDARY.md). The public branch contains the offline renderer and provenance checks; the source briefing, curated inputs, results and qualitative figure assets stay in the restricted local delivery. P1-F06 and P2-F05 are not estimated.

**V3 technical increment:** [revised P1-F04 and P1-F05 with captions and results](09_PUBLICATION_INTEGRATION/PAPER_01_V3_TECHNICAL.md). Regenerate with `python -B AGORA_WORKSHOP_ANALYSIS/scripts/refine_v3_technical.py --out OUTPUT --figure P1-F04` (or `P1-F05`). The source-grounded qualitative upgrade is not included in this increment.

**V2:** see [new findings](V2_FINDINGS.md), [identifier mapping and completion states](FIGURE_VERSION_MAPPING.csv), [reproduction](V2_REPRODUCE.md), and the public plates in [05_PAPER_01_FIGURES/V2](05_PAPER_01_FIGURES/V2). The original V1 files below remain as historical outputs. Unreleased case mappings, qualitative figures and report aggregates are local only.

This is an analysis-only workspace within AGORA. It does not modify the experimental runtime, collection plan, or annotation codebook. See [analysis report](SCIENTIFIC_ANALYSIS_REPORT.md), [figure inventory](FIGURE_INDEX.md), [data availability](DATA_AVAILABILITY.md) and [reproduction](REPRODUCE.md).

Base: public `master` at `7b6a4dc73dc2cf386a72c933aff09ae1794ca417`. WP06 verification is pinned separately to [PR #27](https://github.com/criticaldata/agoraworkshop/pull/27), `2ad3d49398b54c82d8b2009f4b8c2641e1e5aac6`, whose history incorporates PRs #22–26. The offline scripts do not import the engine. Using master as the review base keeps pre-existing implementation changes out of the analysis diff and does not imply master implements the tested WP06 capabilities.

The controlled local distribution contains additional unverified report aggregates and interpretive figures. This repository includes no confidential corpus, checkpoint data, calibration material, adjudication or coder return.
