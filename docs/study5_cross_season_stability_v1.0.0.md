# Study 5 — Cross-Season Stability and Rolling Reselection (Task 33)

## Integrity and scope

Frozen protocol verification: **PASS** (25 registered entries); Task 31: **PASS** (27 artifacts); Task 32: **PASS** (23 artifacts). Stored forecasts were reused; **zero model refits** were run.

The analysis processed 207,880 validation prediction rows and 808,480 OOS prediction rows. It created 1,440 chronological strategy-origin ledger rows across both the 40-fixture primary rule and 100-fixture sensitivity. Fixed and rolling selectors agreed on the first OOS fold in all available cases; mismatches: 0.

The OOS artifact labels the two configuration batches `oos` and `out_of_sample`; these were canonicalized and combined by fixture/configuration key. All candidate cycles are marked complete. Each rolling selection used the immediately preceding completed cycle’s stored candidate predictions, with no future-cycle rows.

## Fixed versus rolling paired performance

Differences below are **fixed loss − rolling loss**, so positive values favor rolling reselection. Each estimate uses identical successful fixtures for that strategy pair. Equal-competition aggregation is primary; match-weighted is complementary. These are descriptive estimates; no formal inference was run.

| Gender | Strategy | Paired fixtures | Competitions | Log Loss equal-comp | Log Loss match-weighted | RPS equal-comp | RPS match-weighted |
|---|---|---:|---:|---:|---:|---:|---:|
| men | best_linear_horizon | 34975 | 28 | 0.0023 | 0.0023 | 0.0004 | 0.0004 |
| men | best_overall_expanding_weight | 33504 | 27 | 0.0016 | 0.0017 | 0.0003 | 0.0003 |
| men | best_positive_exponential | 35214 | 29 | 0.0006 | 0.0006 | 0.0001 | 0.0001 |
| men | best_season_geometric | 34619 | 28 | 0.0004 | 0.0003 | 0.0000 | -0.0000 |
| men | best_uniform_window | 28246 | 23 | 0.0028 | 0.0031 | 0.0006 | 0.0006 |
| women | best_linear_horizon | 1218 | 2 | 0.0194 | 0.0159 | 0.0063 | 0.0053 |
| women | best_overall_expanding_weight | 881 | 2 | 0.0006 | 0.0010 | -0.0005 | -0.0008 |
| women | best_positive_exponential | 2421 | 6 | -0.0013 | 0.0057 | 0.0005 | 0.0016 |
| women | best_season_geometric | 2131 | 6 | -0.0123 | -0.0063 | -0.0025 | -0.0013 |
| women | best_uniform_window | 444 | 1 | 0.0040 | 0.0040 | 0.0016 | 0.0016 |

### Full-denominator availability and coverage

| Gender | Strategy | Fixed selection availability | Rolling selection availability | Fixed prediction coverage | Rolling prediction coverage |
|---|---|---:|---:|---:|---:|
| men | best_uniform_window | 84.3% | 81.0% | 83.2% | 80.1% |
| men | best_positive_exponential | 97.4% | 96.3% | 96.7% | 95.6% |
| men | best_linear_horizon | 97.2% | 96.8% | 96.0% | 95.7% |
| men | best_season_geometric | 96.1% | 96.0% | 95.1% | 95.0% |
| men | best_overall_expanding_weight | 94.6% | 92.0% | 93.8% | 91.3% |
| women | best_uniform_window | 27.0% | 13.5% | 25.7% | 12.7% |
| women | best_positive_exponential | 73.9% | 81.5% | 69.0% | 77.9% |
| women | best_linear_horizon | 47.4% | 42.6% | 46.5% | 41.2% |
| women | best_season_geometric | 73.9% | 70.1% | 69.1% | 66.7% |
| women | best_overall_expanding_weight | 47.4% | 28.7% | 46.2% | 28.1% |

The denominator includes every OOS candidate fixture. `strategy_availability_and_coverage.csv` separates unavailable selections, fit failures, empty positive-weight support, prediction failures and successful predictions; the 100-fixture sensitivity is included.


Per-competition paired comparisons are in `fixed_vs_rolling_performance.csv`; per-competition-season-fold comparisons are in `fixed_vs_rolling_season_level.csv`. Coverage is reported separately over every candidate fixture, including unavailable selectors, fit failures and prediction failures.

## Selection stability

Selection ledgers retain preceding cycle, target cycle, candidate intersection, adequacy, chosen configuration and explicit unavailable states. The 100-fixture sensitivity is stored separately and does not replace the primary 40/80 rule. Configuration and weighting-family transition matrices, eligibility transitions across selector cycles, within-family parameter change magnitudes, persistence, changes by fold and performance by OOS fold and on post-initial folds are provided as tables.

Selection-change versus unchanged performance is descriptive and is not interpreted causally. `descriptive_performance_when_selection_changes.csv` compares the fixed and rolling chosen forecast losses within those subsets. Common-sample summaries across all five strategies are in `five_strategy_common_intersection_summary.csv` when an intersection exists.

`performance_by_oos_fold.csv` reports fold and elapsed-cycle paired differences. `post_initial_fold_performance.csv` excludes the first OOS fold as a complementary summary. `pairwise_strategy_common_intersections.csv` and `five_strategy_common_intersection_summary.csv` report pairwise and all-five successful fixture intersections separately for fixed and rolling strategies. Season-level fixed-versus-rolling results remain available in `fixed_vs_rolling_season_level.csv`.

## Coverage and limitations

Prediction coverage uses the full target fixture denominator. Selection-unavailable rows remain in the denominator and are not given a fallback configuration. OOS winners are retrospective descriptions and are not treated as deployable strategies. No formal bootstrap inference, additional model fitting or Task 34 explanatory analysis was performed.

This task compares selectors using the same archived configurations and predictions. It does not update the frozen protocol or resolve any competition based on OOS performance.

## Reproducibility

Run from the repository root with `.venv/bin/python scripts/study5_cross_season_stability_v1_0_0.py`. Input and output SHA-256 hashes are recorded in `artifact_integrity_manifest.json`; execution and preflight checks are in `execution_preflight_and_report.json`.
