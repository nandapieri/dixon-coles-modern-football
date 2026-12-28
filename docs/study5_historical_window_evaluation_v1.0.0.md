# Study 5 — Historical Window Evaluation (Experiment A)

## Execution and integrity

Experiment A evaluated the seven frozen uniform-weight Dixon–Coles configurations across all 38 candidate competitions. Validation used 10,394 fixtures and generated **72,758** configuration-specific rows. OOS used 40,424 fixtures across all **144** candidate folds and generated **282,968** rows. These totals match the preflight denominators exactly. Failed fits, prediction failures and empty-support cases remain explicit rows.

Before execution, 59 scientific manifest entries matched their recorded hashes. The frozen benchmark script hash was reconciled separately against the documented reporting-only amendment and its benchmark manifest; the scientific manifest was not modified. The 118,223 date/configuration fingerprint rows were inventoried, and each actual fit task recomputed and compared both fingerprints before fitting.

All 38 initial validation cycles ran first. The fixed selection manifest was persisted before OOS performance aggregation: **24 competitions selected a winner and 14 were unavailable** under the frozen requirement of at least 40 successful seven-window common fixtures and 80% of validation candidates. The original 100-fixture sensitivity was met by 24. Unavailable selections had no fallback and were not selected from OOS results.

Execution used two workers, scratch data and atomic resumable checkpoints under `/private/tmp/study5_task31_v1_0_0`. Fingerprints avoided 16,027 repeated fit requests; cached fitted models also avoided 45,499 repeated fixture prediction calls. Summed fit-call time across workers was 40.2 minutes, and prediction-call time was 19.3 seconds. The OOS first-to-last checkpoint span was about 21.2 minutes. **Exact end-to-end wall time was not captured in one timer** during the initial run; checkpoint timing implies about 29.5 minutes from validation startup through the last OOS checkpoint. The final 42-second aggregation/resume pass reused all completed checkpoints and performed no fitting. One initial scratch CSV serialization wrote literal `\n` bytes; I repaired the local line endings and checkpoint hashes, then verified all forecast row counts without refitting. The report records both the checkpoint runner hash and the final reproducible runner hash.

## OOS full-denominator coverage

| Gender | Window | Candidate rows | Successful | Coverage | Fit-failed | Empty support | Prediction-failed |
|---|---|---:|---:|---:|---:|---:|---:|
| Men | 3 months | 36864 | 32609 | 88.46% | 895 | 150 | 3210 |
| Men | 6 months | 36864 | 35952 | 97.53% | 167 | 4 | 741 |
| Men | 12 months | 36864 | 36295 | 98.46% | 192 | 0 | 377 |
| Men | 18 months | 36864 | 36294 | 98.45% | 312 | 0 | 258 |
| Men | 24 months | 36864 | 36235 | 98.29% | 378 | 0 | 251 |
| Men | 36 months | 36864 | 36035 | 97.75% | 617 | 0 | 212 |
| Men | Expanding | 36864 | 36046 | 97.78% | 624 | 0 | 194 |
| Women | 3 months | 3560 | 2556 | 71.80% | 204 | 54 | 746 |
| Women | 6 months | 3560 | 2951 | 82.89% | 182 | 8 | 419 |
| Women | 12 months | 3560 | 3257 | 91.49% | 226 | 0 | 77 |
| Women | 18 months | 3560 | 3175 | 89.19% | 345 | 0 | 40 |
| Women | 24 months | 3560 | 3171 | 89.07% | 356 | 0 | 33 |
| Women | 36 months | 3560 | 3204 | 90.00% | 328 | 0 | 28 |
| Women | Expanding | 3560 | 3122 | 87.70% | 414 | 0 | 24 |

Across both gender strata, 270,902 of 282,968 rows succeeded (95.74%). Failure-row counts were {'empty_positive_support': 216, 'fit_failed': 5240, 'prediction_failed': 6610}. Common reasons included optimizer iteration limits, positive directional derivative, unknown teams, invalid unnormalized score grids and negative probability grids. No model fits were retried. Full failure strings are in `oos_failure_reasons.csv`.

## Seven-window common-sample performance

The common sample is the successful fixture intersection across all seven windows within each gender stratum. Match-weighted pooled scores and equal-competition averages are both reported. Lower Log Loss/RPS is better. These are descriptive estimates; Task 31 does not run the registered bootstrap inference.

| Gender | Window | Fixtures | Competitions | Match Log Loss | Match RPS | Equal-comp Log Loss | Equal-comp RPS |
|---|---|---|---|---|---|---|---|
| Men | 3 months | 31209 | 30 | 1.103509 | 0.226037 | 1.102507 | 0.225696 |
| Men | 6 months | 31209 | 30 | 1.051495 | 0.216182 | 1.047804 | 0.215909 |
| Men | 12 months | 31209 | 30 | 1.033839 | 0.212290 | 1.028534 | 0.211798 |
| Men | 18 months | 31209 | 30 | 1.029621 | 0.211409 | 1.024632 | 0.210936 |
| Men | 24 months | 31209 | 30 | 1.028580 | 0.211258 | 1.023863 | 0.210869 |
| Men | 36 months | 31209 | 30 | 1.028130 | 0.211355 | 1.023796 | 0.211066 |
| Men | Expanding | 31209 | 30 | 1.029340 | 0.211864 | 1.024748 | 0.211440 |
| Women | 3 months | 1767 | 8 | 0.976607 | 0.198067 | 1.038426 | 0.211408 |
| Women | 6 months | 1767 | 8 | 0.914891 | 0.186565 | 0.962995 | 0.197951 |
| Women | 12 months | 1767 | 8 | 0.899125 | 0.183793 | 0.931432 | 0.193013 |
| Women | 18 months | 1767 | 8 | 0.904651 | 0.185864 | 0.933726 | 0.193968 |
| Women | 24 months | 1767 | 8 | 0.906189 | 0.186795 | 0.930549 | 0.193157 |
| Women | 36 months | 1767 | 8 | 0.913729 | 0.189826 | 0.932387 | 0.195551 |
| Women | Expanding | 1767 | 8 | 0.919492 | 0.191627 | 0.937417 | 0.196555 |

The seven-window common sample contains **31,209 men’s fixtures across 30 competitions** and **1,767 women’s fixtures across 8 competitions**. For women, the equal-competition Log Loss minimum is 24 months (0.930549); the match-weighted minimum is 12 months (0.899125). These minima differ because the aggregations weight competitions and fixtures differently. Pairwise intersections are calculated independently for each of the 21 contrasts.

## Fixed windows versus uniform expanding

All contrast tables use **reference/baseline loss minus candidate loss; positive values favor the named candidate**. Here each fixed window is the reference and uniform expanding is the candidate, so positive values favor expanding history. Pairwise comparisons use their own common successful fixtures.

| Gender | Fixed window | Common fixtures | Competitions | LL match-weighted | LL equal-comp | RPS match-weighted | RPS equal-comp |
|---|---|---|---|---|---|---|---|
| Men | 3 months | 32118 | 30 | 0.074668 | 0.077379 | 0.014142 | 0.014142 |
| Men | 6 months | 35355 | 30 | 0.027024 | 0.028741 | 0.005359 | 0.005624 |
| Men | 12 months | 35691 | 30 | 0.006222 | 0.006507 | 0.000739 | 0.000904 |
| Men | 18 months | 35708 | 30 | 0.001047 | 0.001230 | -0.000310 | -0.000227 |
| Men | 24 months | 35732 | 30 | -0.000313 | -0.000339 | -0.000523 | -0.000479 |
| Men | 36 months | 35705 | 30 | -0.000544 | -0.000471 | -0.000382 | -0.000300 |
| Women | 3 months | 2272 | 8 | 0.045312 | 0.049036 | 0.004261 | 0.006549 |
| Women | 6 months | 2627 | 8 | -0.003278 | 0.005275 | -0.004092 | -0.001178 |
| Women | 12 months | 2927 | 8 | -0.023706 | -0.007093 | -0.008245 | -0.003069 |
| Women | 18 months | 2852 | 8 | -0.015358 | 0.002206 | -0.005190 | -0.000506 |
| Women | 24 months | 2832 | 8 | -0.014561 | -0.006353 | -0.004877 | -0.002923 |
| Women | 36 months | 2972 | 8 | -0.005073 | -0.002884 | -0.001513 | -0.000945 |

All 21 pairwise window contrasts and six fixed-window-versus-expanding contrasts are retained in the pairwise CSVs, including competition-level results. Season-level successful-sample and seven-window common-sample results are in `oos_season_level_performance.csv`.

## Fixed validation-selected window versus expanding

For this contrast, uniform expanding is the reference/baseline and the validation-selected window is the candidate; positive values favor the selected window.

| Gender | Eligible competitions | Paired OOS fixtures | LL expanding − selected (equal-comp) | RPS expanding − selected (equal-comp) | LL expanding − selected (match-weighted) | RPS expanding − selected (match-weighted) |
|---|---|---|---|---|---|---|
| Men | 23 | 30561 | -0.003992 | -0.000567 | -0.004368 | -0.000540 |
| Women | 1 | 891 | 0.014938 | 0.005110 | 0.014938 | 0.005110 |

## Training depth and limits

Each forecast row keeps nominal window, realized positive-history span, oldest/newest match ages, positive training match counts, team appearance observations, competition and team ESS, full-window availability, and cold-start indicators. See `historical_depth_team_ess_diagnostics_by_competition_season.csv` and `oos_gender_configuration_training_diagnostics.csv`. The early partial-window forecasts remain in the primary evaluation; the full-window field supports the registered sensitivity.

Successful forecasts measure model estimability separately from historical availability. Team IDs remain those of the source competition archives. Some seasons were previously examined in Studies 1–4, so chronological OOS forecasts are not independent research replication. No final competition subset was chosen. Experiment B, rolling reselection, statistical inference and additional fitting sensitivities remain unrun.

## Reproduction and artifacts

Run from the repository root:

```bash
.venv/bin/python -m scripts.study5_historical_window_evaluation_v1_0_0 --scratch-dir /private/tmp/study5_task31_v1_0_0 --workers 2
```

Validation/OOS Parquet files, selection manifests, coverage/performance/diagnostic CSVs and the integrity manifest are in `results/tables/study5_historical_window_evaluation/v1.0.0/`. Figures are under `results/figures/study5_historical_window_evaluation_v1.0.0/`.
