# Women's football model evaluation — Task 24

This report follows frozen Study 4 protocol v1.0.0. Results are descriptive; no inference or matched men's refit is included. The frozen manifest is verified before execution. See [`execution_manifest.csv`](../results/tables/womens_football_model_evaluation/execution_manifest.csv), which pins outputs by checksum.

## Procedure

The runner reuses the Study 3 `fit_model`, probability checks, scoring functions and registered settings. It evaluates all eight frozen competition splits with date-wise expanding histories and resumable, per-date/configuration JSON checkpoints. Validation evaluates Poisson, unweighted Dixon–Coles and all six weighted Dixon–Coles decay values. Each competition's decay is selected by validation log loss on the common successful sample across all eight configurations, with the frozen exact-tie rule. Selections and development-plus-validation explanatory features are sealed before the test step. Test evaluates Poisson, unweighted Dixon–Coles and the selected weighted configuration only.

Test loss and gains use each pair's common successful fixtures; the three-model common sample is reported separately. Failures are retained and coverage denominators remain all eligible fixtures. RPS and log loss are computed only for valid forecasts. No clipping, fallback, retry or imputation is used. Unseen teams and optimization failures retain explicit status and reason.

## Descriptive test results

Positive gain favors the second model in each comparison. Values below use the pairwise test sample; the output tables also include common-three results.

| Competition | Selected ξ | A log-loss gain | A RPS gain | B log-loss gain | B RPS gain | Paired n A/B |
|---|---:|---:|---:|---:|---:|---:|
| A-League Women | 0.0050 | +0.0092 | +0.0012 | −0.0501 | −0.0161 | 58 / 53 |
| Brasileirão Feminino A1 | 0.0036 | +0.0003 | +0.0001 | +0.0065 | +0.0019 | 116 / 116 |
| WSL | 0 | +0.0038 | −0.0002 | 0 | 0 | 104 / 104 |
| Frauen-Bundesliga | 0.0009 | −0.0018 | −0.0002 | +0.0331 | +0.0077 | 128 / 126 |
| Toppserien | 0.0070 | +0.0099 | +0.0007 | +0.2186 | +0.0733 | 63 / 58 |
| Liga F | 0.0050 | +0.0005 | +0.0000 | +0.0623 | +0.0229 | 240 / 238 |
| Damallsvenskan | 0.0070 | +0.0140 | +0.0005 | +0.1417 | +0.0356 | 167 / 167 |
| NWSL | 0 | +0.0864 | +0.0086 | 0 | 0 | 112 / 112 |

Match-weighted pooled pairwise gains were **+0.0136 log loss / +0.0012 RPS for A** (988 pairs) and **+0.0549 / +0.0164 for B** (974 pairs). Equal-competition means were +0.0153 / +0.0014 for A and +0.0515 / +0.0157 for B. These are descriptive estimates with no inferential tests. Zero-decay WSL and NWSL B forecasts equal the unweighted Dixon–Coles model; the recorded maximum probability difference was 0 with no status differences. Norway and Sweden selected the largest grid value (ξ=.007), so the prespecified grid may not bracket their preferred value.

On test fixtures, model coverage ranged from 61.5% to 100.0%; the lowest was NWSL Dixon–Coles (112/182), followed by Norway Dixon–Coles (63/90). The test produced 105 failed optimization dates (259 prediction rows, all iteration-limit errors), 11 distinct fixtures with an unseen team (33 configuration rows), and 5 fixtures with invalid normalized probabilities (5 rows). Validation had 93 failed optimization dates (256 rows), 5 unseen fixtures (40 configuration rows) and 14 fixtures with invalid normalized probabilities (21 rows). All are retained in diagnostics/failure tables. Such uneven coverage changes the composition of paired samples and materially limits interpretation, especially for Norway and NWSL. Validation decay selection used common samples of 39–228 fixtures per competition; selected xi and common-sample counts are in `validation_selections.csv`.

## Outputs

Tables are under [`results/tables/womens_football_model_evaluation/`](../results/tables/womens_football_model_evaluation/); focused log-loss and RPS figures are under [`results/figures/womens_football_model_evaluation/`](../results/figures/womens_football_model_evaluation/). Validation predictions, common IDs, decay selection, fit diagnostics and pretest features were stored before test evaluation. The execution manifest hashes report tables and figures. Checkpoints are under `data/processed/womens_model_evaluation_cache/` and allow restart without changing fit inputs.

The eight competitions have small and heterogeneous sample sizes, especially A-League Women (70 test fixtures) and Toppserien (90). Team IDs and all calendar-completeness caveats remain as in the frozen protocol. Descriptive pooled means do not replace Task 25 inference.
