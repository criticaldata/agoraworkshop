# V2 regeneration and release boundaries
From AGORA_WORKSHOP_ANALYSIS:

```sh
python -B -m unittest discover -s scripts -v
python -B scripts/refine_v2.py --out /path/to/new/output
```

V2 is the separately numbered publication edition; existing V1 outputs are retained as historical assets. Consult FIGURE_VERSION_MAPPING.csv before citing or replacing references. Use `--figure P1-F04` to generate an individual plate. Restricted figures require `--restricted-input` and an output directory outside the checkout. The accompanied JSON is authorized-team-only and must not be distributed to blinded annotators. No live provider is needed for any command.

The two mock bundles can be independently regenerated with the existing `prepare_inputs.py` command. Invocation/report and qualitative profiles still require normalized original data; see the operational/qualitative pipeline docstrings. A valid source span, contribution and workshop are separate units. Missing or unassessed is not a negative observation.
