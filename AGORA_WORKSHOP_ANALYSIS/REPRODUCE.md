# Offline reproduction

Python 3.12 recommended. Install `scripts/requirements.txt` (analysis-only dependencies). No engine or provider configuration is required.

```sh
python -B -m unittest discover -s AGORA_WORKSHOP_ANALYSIS/scripts -v
python -B AGORA_WORKSHOP_ANALYSIS/scripts/run_all.py
python -B AGORA_WORKSHOP_ANALYSIS/scripts/run_all.py --figure P1-F03
```

The public figures regenerate from the shipped safe aggregates and a design schedule. To recompute those inputs using authorized local files, run `scripts/prepare_inputs.py --closure-doc PATH --mock-root PATH --prior PATH`. The source paths are inputs, not fetched. The local publication package includes a restricted `local_inputs.json` for the synopsis and reported ceiling plates; use `run_all.py --restricted-input PATH --restricted-output DIRECTORY`. Never point restricted output into the Git checkout. Run the same render command with `--figure` to render one local plate.

The analysis-only model and qualitative tools consume authorized records normalized to their schemas; they are not data-access tools, and do not generate labels or adjudicate original coder records. Production gateways, website changes, and live calls are out of scope. Reproducibility metadata and verification are under 08_REPRODUCIBILITY.

For authorized inputs, run `python -B scripts/operational.py NORMALIZED_JSON` and `python -B scripts/qualitative.py NORMALIZED_JSON` from this workspace. Their docstrings specify the input contracts. Keep empirical JSON and its derived model-specific summaries in a restricted directory pending release. The local gallery assembler also requires Poppler's `pdftoppm` on PATH.
