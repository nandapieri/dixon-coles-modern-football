# Study 4 — publication handover

## Status

Study 4 v1.0.0 model evaluation and frozen statistical analysis are complete. This handover contains no protocol amendment, model refit, new data acquisition, or matched men's evaluation. The primary findings are reported in [final scientific findings](study4_final_scientific_findings.md); methods, full competition estimates, sensitivity registry and diagnostics are in the [statistical inference report](womens_football_statistical_inference.md).

## Publication-ready material

- Primary pooled LL and RPS estimates: `results/tables/womens_football_statistical_inference/pooled_primary_inference.csv`.
- Competition estimates and pointwise weekly intervals: `competition_level_inference.csv`.
- Full sensitivity estimates and completion statuses: `sensitivity_inference.csv` and `sensitivity_completion_registry.csv`.
- Exploratory correlations, pair-bootstrap and conditional intervals, exact permutation p-values and Holm results: `exploratory_association_inference.csv`.
- Model/pair coverage, missing-fixture profiles and failure reasons: `test_coverage.csv`, `available_missing_fixture_diagnostics.csv`, and `prediction_failure_reason_counts.csv`.
- Source/output hashes and execution parameters: `execution_manifest.csv`, `execution_metadata.json`, and `seed_registry.csv`.
- 300 dpi figures: `results/figures/womens_football_statistical_inference/`.

## Reporting cautions

1. Keep A and B definitions, sample scope and positive-gain direction explicit. Log loss uses 988/974 pairwise fixtures for A/B; secondary RPS uses the 974-fixture three-model common sample for both. Report model coverage alongside scores.
2. Present pointwise weekly-block intervals and Holm-adjusted primary p-values. Competition estimates are descriptive intervals, not a family of competition-specific tests.
3. Keep the two post-hoc sensitivities visibly labelled and outside confirmatory families. B is attenuated when Damallsvenskan, Toppserien and Liga F are removed together; excluding Rosengård fixtures reduces but does not erase the Swedish/pooled B gain.
4. Describe feature associations as exploratory. H1's exact permutation p-value is borderline, while its competition-pair interval is wide; H2 and H3 duplicate because the observed signed rho medians are all positive.
5. Explain that missing predictions are not recovered and successful-pair samples may be compositionally selective. A-League, WSL, Norway and NWSL have notably lower pair coverage.
6. Compare men's results only as an archive-level descriptive contrast. The studies are unmatched in periods, historical depth, evaluation vintages and volume; do not make a causal gender claim.
7. Do not introduce unmeasured squad continuity or similar mechanisms as explanations.

## Deferred or infeasible work

Flagged format/COVID sensitivities requiring altered training histories and refits were not executed. Norway split-stage forecasts and a played WSL result for the administrative slot are absent from frozen inputs. Matched men's evaluation remains infeasible from existing archived predictions under the comparative design. Any new refits or matched analyses require a separately approved plan.

## Reproduction

From the repository root, with the recovered locked environment:

```sh
PYTHONPATH=src MPLBACKEND=Agg MPLCONFIGDIR=/tmp/study4-mpl-cache \
  .venv/bin/python scripts/validate_study4_protocol.py
PYTHONPATH=src MPLBACKEND=Agg MPLCONFIGDIR=/tmp/study4-mpl-cache \
  .venv/bin/python scripts/womens_statistical_inference.py
PYTHONPATH=src MPLBACKEND=Agg MPLCONFIGDIR=/tmp/study4-mpl-cache \
  .venv/bin/python -m pytest -q tests/test_womens_statistical_inference.py
```

The inference reads the frozen candidate data and Task 24 archive, verifies their manifests, and uses the Task 19 checkpoint pattern. It does not expose a fitting entry point.
