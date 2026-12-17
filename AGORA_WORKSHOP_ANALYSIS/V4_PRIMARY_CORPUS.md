# V4: controlled primary-corpus analysis

This public repository defines an offline interface for checking a custodian-supplied corpus and building a restricted research edition. It does not distribute the corpus, primary source index, quotations, derived analyses, model bindings, or figures generated from restricted inputs. The previous V3 index and release are historical; its unestimated panels were not observations. V4 has an operational P1-F06 and an exploratory, non-model P2-F05 in the restricted edition only.

## Run outside the checkout

Run with Python 3.12 and the existing pinned dependencies in `scripts/requirements.txt`. Keep the input and output under access control. Do not use the output as annotator material or in a public workspace.

```text
python -m unittest discover -s AGORA_WORKSHOP_ANALYSIS/scripts -p "test*.py"
python AGORA_WORKSHOP_ANALYSIS/scripts/primary_corpus.py <restricted-extracted-corpus> --restricted-output <restricted-derived-directory>
python AGORA_WORKSHOP_ANALYSIS/scripts/render_primary_v4.py <restricted-analysis.json> <restricted-cases.json> --restricted-output <restricted-figure-directory>
```

The verifier checks inventory, SHA-256, unique run/artifact IDs, the roster, stage applicability, per-workshop order, timestamp ordering, individual JSON-string content hashes, common prompts and exact byte reconstruction of readable transcripts and original final reports. File hashes asserted for upstream bundles do not count as reverified without the originals. An opening notice is not a contribution. No report for a non-report condition is structural non-applicability, not a failed or missing report. A final exported report does not establish the contents of its production stages.

## Neutral schemas and evidence boundaries

| Table or input | Grain | Interpretation |
| --- | --- | --- |
| `workshops.csv` | One retained workshop | Primary unit for grouping. |
| `rounds.csv` | One workshop × round | Completeness plus public record timing and length. |
| `turns.csv` | One public record | Lexical length and adjacent record timestamp gap; not provider latency. First gap per workshop is undefined. |
| `slots.csv` | One local participant slot per workshop | Text share, not influence. Slots are not model bindings. |
| `reports.csv` | One eligible original final | Lexical report/transcript length ratio; not semantic compression or fidelity. No supplemental rows. |
| `lexical_cues.csv` | One matched character span | Deterministic surface cue. Not a judgment of target, stance, uptake or withdrawal. |
| `cases.json` (authorized input) | One analyst-selected case per workshop | Workshop, lens, candidate interpretation, status and verbatim source anchors with artifact ID, stage, coordinates (zero-based half-open Unicode and UTF-16 offsets), and content digest. Never a human annotation or a sample for estimating prevalence. |

`primary_blinding.py` supports synthetic evaluation of coordinator-keyed slot relabeling. Metadata masking does not eliminate free-text leakage, speaker-order cues or structural differences in outputs. The helper is not a change to calibration v0.1.1, is not an annotation release pipeline and makes no claim of successful real-data blinding. Actual coding, disagreement adjudication and calibration transfer require independent human validation under the approved governance process.

All underlying engine files, protocol, codebook, dependencies and website are unchanged. Separate private versioning requires a verified private destination, custodian approval of named readers and exclusion of active blinded annotators. No settings or publication permissions are inferred from repository visibility alone.
