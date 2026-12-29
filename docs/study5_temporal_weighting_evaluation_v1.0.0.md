# Study 5 — Temporal Weighting Evaluation (Experiment B)

## Execution and integrity

The frozen scientific manifest passed (60 of 60 entries); the separate runtime benchmark amendment matched its recorded hash. All 27 Task 31 artifacts passed their integrity manifest. Task 31 values were checked without refitting: women’s seven-window common-sample equal-competition Log Loss minimum is 24 months (0.930549); the match-weighted minimum is 12 months. Both Task 31 report tables use **reference/baseline loss minus candidate loss; positive favors the candidate**. These are reporting-only corrections; Task 31 prediction artifacts remain unchanged.

Experiment B evaluated the 13 frozen nonuniform configurations. The seven uniform configurations were reused from Task 31. Combined artifacts contain 207,880 validation rows and 808,480 OOS rows across all 20 configurations. Validation completed first; four selection-specific validation intersections and manifests were persisted before OOS processing. No fit was retried and no configuration was selected from OOS results. The exact wall time for the successful resume invocation (preflight, verification/reuse of completed validation and OOS checkpoints, aggregation and artifact generation) was 83.22 seconds (1.39 minutes) with two workers. The combined Task 32 fit-call CPU time recorded in the checkpoints was 92.19 minutes. The earlier invocation completed all fits but hit consolidation errors, so its complete elapsed wall time is not recoverable; no fitting was repeated. Scratch checkpoints were stored in `/private/tmp/study5_task32_temporal_weighting`.

## Experiment B common-sample performance

The common sample is the successful intersection across uniform expanding and all 13 nonuniform configurations, separately within men’s and women’s OOS fixtures. Lower Log Loss/RPS is better. Equal-competition and match-weighted aggregation are both shown.

| Gender | Configuration | Fixtures | Competitions | LL equal-comp | RPS equal-comp | LL match-weighted | RPS match-weighted |
|---|---|---|---|---|---|---|---|
| men | uniform_expanding | 33670 | 30 | 1.026968 | 0.211380 | 1.028508 | 0.211338 |
| men | exponential_xi_0.0009 | 33670 | 30 | 1.022642 | 0.209904 | 1.024370 | 0.209926 |
| men | exponential_xi_0.0018 | 33670 | 30 | 1.020747 | 0.209197 | 1.022511 | 0.209247 |
| men | exponential_xi_0.0036 | 33670 | 30 | 1.022046 | 0.209341 | 1.023734 | 0.209371 |
| men | exponential_xi_0.005 | 33670 | 30 | 1.025223 | 0.210083 | 1.026785 | 0.210075 |
| men | exponential_xi_0.007 | 33670 | 30 | 1.030869 | 0.211478 | 1.032366 | 0.211438 |
| men | linear_T_180 | 33670 | 30 | 1.066407 | 0.219282 | 1.066629 | 0.219058 |
| men | linear_T_365 | 33670 | 30 | 1.035373 | 0.212494 | 1.036402 | 0.212273 |
| men | linear_T_730 | 33670 | 30 | 1.024440 | 0.209976 | 1.025912 | 0.209917 |
| men | linear_T_1460 | 33670 | 30 | 1.022476 | 0.209798 | 1.024127 | 0.209792 |
| men | season_gamma_0.25 | 33670 | 30 | 1.023533 | 0.209696 | 1.025275 | 0.209711 |
| men | season_gamma_0.5 | 33670 | 30 | 1.020657 | 0.209124 | 1.022449 | 0.209178 |
| men | season_gamma_0.75 | 33670 | 30 | 1.022911 | 0.209991 | 1.024621 | 0.210008 |
| men | season_gamma_0.9 | 33670 | 30 | 1.025220 | 0.210802 | 1.026815 | 0.210781 |
| women | uniform_expanding | 1994 | 8 | 0.902431 | 0.190384 | 0.898592 | 0.187606 |
| women | exponential_xi_0.0009 | 1994 | 8 | 0.891989 | 0.187304 | 0.886820 | 0.184150 |
| women | exponential_xi_0.0018 | 1994 | 8 | 0.884674 | 0.185029 | 0.877570 | 0.181273 |
| women | exponential_xi_0.0036 | 1994 | 8 | 0.879400 | 0.182788 | 0.868844 | 0.178068 |
| women | exponential_xi_0.005 | 1994 | 8 | 0.880354 | 0.182587 | 0.867265 | 0.177206 |
| women | exponential_xi_0.007 | 1994 | 8 | 0.886379 | 0.183489 | 0.870386 | 0.177404 |
| women | linear_T_180 | 1994 | 8 | 0.957668 | 0.194671 | 0.925884 | 0.187006 |
| women | linear_T_365 | 1994 | 8 | 0.888810 | 0.183923 | 0.872578 | 0.177845 |
| women | linear_T_730 | 1994 | 8 | 0.885789 | 0.184628 | 0.873050 | 0.179232 |
| women | linear_T_1460 | 1994 | 8 | 0.890434 | 0.186928 | 0.884881 | 0.183567 |
| women | season_gamma_0.25 | 1994 | 8 | 0.881270 | 0.183148 | 0.868009 | 0.177742 |
| women | season_gamma_0.5 | 1994 | 8 | 0.884405 | 0.184892 | 0.876089 | 0.180803 |
| women | season_gamma_0.75 | 1994 | 8 | 0.893029 | 0.187616 | 0.887936 | 0.184441 |
| women | season_gamma_0.9 | 1994 | 8 | 0.898039 | 0.189281 | 0.894300 | 0.186444 |

## Full-denominator coverage

Coverage uses all candidate OOS fixtures in the denominator; failures remain in the prediction and failure artifacts.

| Gender | Configuration | Candidates | Successes | Coverage | Fit failures | Empty support | Prediction failures |
|---|---|---|---|---|---|---|---|
| men | exponential_xi_0.0009 | 36864 | 36312 | 98.50% | 354 | 0 | 198 |
| men | exponential_xi_0.0018 | 36864 | 36493 | 98.99% | 173 | 0 | 198 |
| men | exponential_xi_0.0036 | 36864 | 36616 | 99.33% | 48 | 0 | 200 |
| men | exponential_xi_0.005 | 36864 | 36651 | 99.42% | 11 | 0 | 202 |
| men | exponential_xi_0.007 | 36864 | 36612 | 99.32% | 35 | 0 | 217 |
| men | linear_T_1460 | 36864 | 36375 | 98.67% | 293 | 0 | 196 |
| men | linear_T_180 | 36864 | 35531 | 96.38% | 229 | 4 | 1100 |
| men | linear_T_365 | 36864 | 36419 | 98.79% | 33 | 0 | 412 |
| men | linear_T_730 | 36864 | 36555 | 99.16% | 56 | 0 | 253 |
| men | season_gamma_0.25 | 36864 | 36570 | 99.20% | 94 | 0 | 200 |
| men | season_gamma_0.5 | 36864 | 36472 | 98.94% | 194 | 0 | 198 |
| men | season_gamma_0.75 | 36864 | 36249 | 98.33% | 423 | 0 | 192 |
| men | season_gamma_0.9 | 36864 | 36126 | 98.00% | 544 | 0 | 194 |
| men | uniform_12_months | 36864 | 36295 | 98.46% | 192 | 0 | 377 |
| men | uniform_18_months | 36864 | 36294 | 98.45% | 312 | 0 | 258 |
| men | uniform_24_months | 36864 | 36235 | 98.29% | 378 | 0 | 251 |
| men | uniform_36_months | 36864 | 36035 | 97.75% | 617 | 0 | 212 |
| men | uniform_3_months | 36864 | 32609 | 88.46% | 895 | 150 | 3210 |
| men | uniform_6_months | 36864 | 35952 | 97.53% | 167 | 4 | 741 |
| men | uniform_expanding | 36864 | 36046 | 97.78% | 624 | 0 | 194 |
| women | exponential_xi_0.0009 | 3560 | 3276 | 92.02% | 260 | 0 | 24 |
| women | exponential_xi_0.0018 | 3560 | 3375 | 94.80% | 160 | 0 | 25 |
| women | exponential_xi_0.0036 | 3560 | 3439 | 96.60% | 87 | 0 | 34 |
| women | exponential_xi_0.005 | 3560 | 3388 | 95.17% | 133 | 0 | 39 |
| women | exponential_xi_0.007 | 3560 | 3379 | 94.92% | 114 | 0 | 67 |
| women | linear_T_1460 | 3560 | 3299 | 92.67% | 235 | 0 | 26 |
| women | linear_T_180 | 3560 | 2898 | 81.40% | 185 | 8 | 469 |
| women | linear_T_365 | 3560 | 3295 | 92.56% | 141 | 0 | 124 |
| women | linear_T_730 | 3560 | 3343 | 93.90% | 174 | 0 | 43 |
| women | season_gamma_0.25 | 3560 | 3357 | 94.30% | 165 | 0 | 38 |
| women | season_gamma_0.5 | 3560 | 3344 | 93.93% | 191 | 0 | 25 |
| women | season_gamma_0.75 | 3560 | 3280 | 92.13% | 255 | 0 | 25 |
| women | season_gamma_0.9 | 3560 | 3186 | 89.49% | 350 | 0 | 24 |
| women | uniform_12_months | 3560 | 3257 | 91.49% | 226 | 0 | 77 |
| women | uniform_18_months | 3560 | 3175 | 89.19% | 345 | 0 | 40 |
| women | uniform_24_months | 3560 | 3171 | 89.07% | 356 | 0 | 33 |
| women | uniform_36_months | 3560 | 3204 | 90.00% | 328 | 0 | 28 |
| women | uniform_3_months | 3560 | 2556 | 71.80% | 204 | 54 | 746 |
| women | uniform_6_months | 3560 | 2951 | 82.89% | 182 | 8 | 419 |
| women | uniform_expanding | 3560 | 3122 | 87.70% | 414 | 0 | 24 |

## Individual comparisons with uniform expanding

All contrasts use **reference/baseline loss minus candidate loss; positive values favor the candidate**. Uniform expanding is the reference and the named weighted configuration is the candidate. Each comparison uses its own paired successful fixture intersection.

| Gender | Candidate | Paired fixtures | Competitions | LL Δ equal-comp | LL Δ match-weighted | RPS Δ equal-comp | RPS Δ match-weighted |
|---|---|---|---|---|---|---|---|
| men | exponential_xi_0.0009 | 35772 | 30 | 0.004208 | 0.004090 | 0.001418 | 0.001390 |
| men | exponential_xi_0.0018 | 35916 | 30 | 0.006314 | 0.006036 | 0.002164 | 0.002090 |
| men | exponential_xi_0.0036 | 36011 | 30 | 0.005128 | 0.004768 | 0.002074 | 0.001972 |
| men | exponential_xi_0.005 | 36031 | 30 | 0.002056 | 0.001735 | 0.001375 | 0.001279 |
| men | exponential_xi_0.007 | 35992 | 30 | -0.003706 | -0.003956 | 0.000013 | -0.000077 |
| men | linear_T_180 | 34949 | 30 | -0.038873 | -0.038264 | -0.007606 | -0.007698 |
| men | linear_T_365 | 35804 | 30 | -0.008466 | -0.008177 | -0.001030 | -0.000959 |
| men | linear_T_730 | 35941 | 30 | 0.002567 | 0.002436 | 0.001424 | 0.001399 |
| men | linear_T_1460 | 35823 | 30 | 0.004260 | 0.004182 | 0.001491 | 0.001484 |
| men | season_gamma_0.25 | 35956 | 30 | 0.003891 | 0.003268 | 0.001847 | 0.001678 |
| men | season_gamma_0.5 | 35900 | 30 | 0.006280 | 0.006042 | 0.002225 | 0.002155 |
| men | season_gamma_0.75 | 35746 | 30 | 0.004017 | 0.003875 | 0.001366 | 0.001323 |
| men | season_gamma_0.9 | 35611 | 30 | 0.001743 | 0.001690 | 0.000569 | 0.000553 |
| women | exponential_xi_0.0009 | 2953 | 8 | 0.014071 | 0.014957 | 0.003862 | 0.004230 |
| women | exponential_xi_0.0018 | 3027 | 8 | 0.023336 | 0.025707 | 0.006414 | 0.007401 |
| women | exponential_xi_0.0036 | 3060 | 8 | 0.031023 | 0.034526 | 0.008759 | 0.010326 |
| women | exponential_xi_0.005 | 3025 | 8 | 0.026558 | 0.033436 | 0.008275 | 0.010673 |
| women | exponential_xi_0.007 | 3009 | 8 | 0.026607 | 0.031634 | 0.007933 | 0.010201 |
| women | linear_T_180 | 2576 | 8 | -0.011503 | -0.006913 | 0.001407 | 0.003367 |
| women | linear_T_365 | 2938 | 8 | 0.018039 | 0.025032 | 0.006360 | 0.008853 |
| women | linear_T_730 | 2986 | 8 | 0.017865 | 0.028300 | 0.005733 | 0.008925 |
| women | linear_T_1460 | 2948 | 8 | 0.016271 | 0.018824 | 0.004472 | 0.005369 |
| women | season_gamma_0.25 | 3009 | 8 | 0.028256 | 0.033451 | 0.008686 | 0.010465 |
| women | season_gamma_0.5 | 2991 | 8 | 0.024370 | 0.025944 | 0.006774 | 0.007548 |
| women | season_gamma_0.75 | 2944 | 8 | 0.012150 | 0.013203 | 0.003347 | 0.003750 |
| women | season_gamma_0.9 | 2880 | 8 | 0.004804 | 0.005143 | 0.001253 | 0.001417 |

## Validation-selected strategies

Selection uses each strategy’s own successful validation fixture intersection, at least 40 common successful fixtures, and at least 80% of that competition’s validation fixtures. The 100-fixture sensitivity is stored. Family ties follow the frozen parameter preferences; overall ties prefer uniform expanding, then higher mean competition ESS on identical fixtures, then lexical configuration ID. Unavailable selections have no fallback.

| Gender | Strategy | Aggregation | Paired OOS fixtures | LL expanding − selected | RPS expanding − selected |
|---|---|---|---|---|---|
| men | best_positive_exponential | equal_competition | 35309 | 0.003873 | 0.001637 |
| men | best_positive_exponential | match_weighted | 35309 | 0.003544 | 0.001546 |
| women | best_positive_exponential | equal_competition | 2265 | 0.003909 | 0.000409 |
| women | best_positive_exponential | match_weighted | 2265 | 0.009497 | 0.003091 |
| men | best_linear_horizon | equal_competition | 34897 | -0.000919 | 0.000401 |
| men | best_linear_horizon | match_weighted | 34897 | -0.000730 | 0.000519 |
| women | best_linear_horizon | equal_competition | 1543 | 0.017233 | 0.005319 |
| women | best_linear_horizon | match_weighted | 1543 | 0.017517 | 0.005602 |
| men | best_season_geometric | equal_competition | 34729 | 0.003696 | 0.001440 |
| men | best_season_geometric | match_weighted | 34729 | 0.003861 | 0.001536 |
| women | best_season_geometric | equal_competition | 2281 | 0.012615 | 0.002772 |
| women | best_season_geometric | match_weighted | 2281 | 0.021495 | 0.006158 |
| men | best_overall_expanding_weight | equal_competition | 34365 | 0.001403 | 0.000956 |
| men | best_overall_expanding_weight | match_weighted | 34365 | 0.001400 | 0.001013 |
| women | best_overall_expanding_weight | equal_competition | 1532 | 0.021177 | 0.007443 |
| women | best_overall_expanding_weight | match_weighted | 1532 | 0.020159 | 0.007410 |

Selected parameters are summarized in `selected_configuration_distribution.csv`; per-competition eligibility and unavailable selections are in `fixed_selection_manifest.csv`. These are descriptive estimates only; no bootstrap inference was run.

## Training history and season distances

Per-competition-season positive training counts, team-level observation quantiles, competition/team ESS, realised history span, full-window availability, and cold-starts are in `oos_competition_season_training_diagnostics.csv` and `oos_team_training_observation_summary.csv`. `season_geometric_cycle_distance_audit.csv` records the season start-year distance and keeps skipped cycle gaps (a two-year label gap has age 2, not age 1). The models use the frozen weight formulas, `w <= 0` filtering, Dixon–Coles settings, and strict `match_date < prediction_date` rule.

## Artifacts and limits

Validation and OOS forecast rows, including failures, are in `validation_predictions.parquet` and `oos_predictions.parquet`. Figures show Experiment B common-sample Log Loss and full-denominator coverage. Rolling reselection, formal statistical inference, additional fitting sensitivities, and OOS-based selection were not run.

Run from the repository root:

```bash
.venv/bin/python -m scripts.study5_temporal_weighting_evaluation_v1_0_0 --scratch-dir /private/tmp/study5_task32_temporal_weighting --workers 2
```
