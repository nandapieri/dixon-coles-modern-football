# Study 5 — Flagged-Cycle Exclusion Sensitivity (Task 35C)

## Scope and frozen decisions

This sensitivity excludes **all WSL 2020/21 match rows from WSL training histories only**. All frozen validation and OOS fixtures remain in the denominator. The scored archive contains 131 matches from the flagged cycle; the documented reason is one awarded fixture without a played regulation score. The sensitivity does not estimate a causal effect of season incompleteness.

The frozen model, weighting functions, team eligibility, optimizer, prediction checks, failure handling and no-retry rule were retained. No other competition or configuration was refit. The source protocol and primary Task 31–35 artifacts were preserved.

## Execution and integrity

Task 31–35 and Task 35B integrity manifests passed before the run. The scientific manifest and frozen model-spec fingerprint also passed. WSL contributes 132 validation fixtures and 264 OOS fixtures. The sensitivity forecast archive has 7,920 rows: 396 fixtures × 20 configurations.

| Workload item | Preflight | Actual |
|---|---:|---:|
| WSL date/configuration histories changed | 1,737 | 1,737 |
| New unique fit keys | 1,562 | 1,562 fit jobs completed |
| Forecast rows needing refresh after exact archive reuse | 4,726 | 4,726 rows regenerated |
| Unchanged forecasts reused | 3,044 | 3,044 |
| Exact same-date/fixture forecasts reused | 150 | 150 |
| Unique model-fixture prediction calls | — | 4,406 |

The 4,726 configuration-specific prediction rows required 4,406 unique model-fixture calls because 320 requests shared an identical fit key and fixture. No fit retries occurred. The local atomic fit checkpoints were written under `/private/tmp`; the resumable pass recovered all 1,562 checkpoints without refitting. Accumulated fit runtime in the checkpoint records was 56.74 seconds; checkpoint creation spanned 28.82 seconds with two workers. Exact end-to-end wall time for the initial pass could not be reconstructed: all fit and prediction jobs checkpointed, then the first final Parquet serialization hit a mixed date-type error. The type was normalized, and the final pass resumed all checkpoints and completed the archive. This serialization issue did not change forecasts or trigger fit retries.

Across all 7,920 validation/OOS rows, 6,875 forecasts succeeded, 677 rows retain fit failures, 360 retain prediction failures and 8 have empty positive support. The 1,562 new fit jobs included 115 failures; 70 unique new model-fixture prediction calls failed prediction validation. These are job/call counts, distinct from configuration-specific affected forecast rows. For the 264 OOS fixtures, the 20 configurations produced 4,520 successful rows, 558 fit-failure rows, 195 prediction-failure rows and 7 empty-support rows. All failures and reasons remain in the forecast archive and failure diagnostics.

## Validation selection and chronological stability

The frozen adequacy rule is at least 40 (or 100 for sensitivity) common successful fixtures **and** at least 80% of the 132-fixture cycle. Both thresholds therefore require 106 common fixtures in WSL.

In initial validation 2022/23, exponential selection was eligible on 124/132 fixtures and selected `exponential_xi_0.005`; season-geometric selection was eligible on 120/132 and selected `season_gamma_0.25`. The uniform-window intersection had 31 fixtures, linear had 76 and overall weighting had 59, so those three selectors were unavailable without fallback.

For 2023/24 validation, the corresponding common intersections were 32 uniform, 99 exponential, 91 linear, 84 season-geometric and 43 overall fixtures. All five selectors were unavailable because each fell below 106. Thus fixed and rolling selections agree in the first OOS fold where available; rolling reselection for 2024/25 is unavailable for every strategy. The primary analysis had eligible rolling exponential and season-geometric selections for that later fold, so exclusion changes selector availability and the H3 paired sample. The 40/80 and 100/80 selections coincide whenever available because the 80% fraction, rather than the minimum count, is binding for 132 fixtures.

All selection ledgers use only a completed cycle earlier than the OOS cycle. Fixed selection uses 2022/23; rolling uses 2022/23 for the first fold and 2023/24 for the second. No OOS result selects a configuration.

## WSL OOS coverage and matched forecasts

Every configuration has the same 264-fixture OOS denominator. Coverage ranges from 73.5% for 3-month uniform and uniform expanding to 96.2% for exponential `xi=0.0036`, `0.005` and `0.007`. Cold-start fixture/configuration rows increased from 38 under primary forecasts to 50 after exclusion, an increase of 12. These are operational outcomes; Log Loss and RPS in the configuration table are calculated on each configuration’s successful forecasts and are not paired rankings.

Matched successful primary-versus-sensitivity fixture comparisons are in `wsl_primary_sensitivity_matched_fixtures.csv`. Uniform windows through 24 months and linear horizons through 730 days have identical predictions on their shared successful fixtures because their support does not include WSL 2020/21 at those prediction dates. All exponential configurations and the longer-support configurations change forecasts. For example, primary minus sensitivity Log Loss is −0.0063 for exponential `xi=0.0018`, −0.0044 for `season_gamma_0.5`, and −0.0063 for linear `T=1460`; negative values favor the primary forecast on those matched fixtures. Coverage differs separately, so these matched-case differences do not describe the full denominator.

The figure compares WSL matched-case Log Loss and full-denominator coverage by configuration.

![WSL configuration performance and coverage](../results/figures/study5_flagged_cycle_exclusion_v1.0.0/wsl_performance_coverage.png)

## Women's pooled registered inference

The comparison sign is reference loss minus candidate loss; positive favors the candidate (for H3, fixed minus rolling, so positive favors rolling). Equal-competition aggregation is primary. Confidence intervals are pointwise percentile 95% intervals from the frozen 10,000-replicate PCG64 calendar-block bootstrap; p-values are null-centered, two-sided with plus-one correction. Holm families remain separate by hypothesis, metric and gender. The table below reports the women's 28-day fixed-competition primary inference for the flagged-cycle sensitivity. Full estimates, RPS, competition-level effects, 7/14/56-day blocks and hierarchical sensitivities are in the CSV artifacts.

| Family | Contrast | Paired fixtures | Equal-competition Log Loss difference | 95% CI | Holm-adjusted p |
|---|---|---:|---:|---:|---:|
| H1 | Uniform 3 months vs expanding | 2,111 | −0.0383 | [−0.0839, 0.0091] | 0.5424 |
| H1 | Uniform 36 months vs expanding | 2,909 | 0.0047 | [0.0000, 0.0101] | 0.4732 |
| H1 | Validation-selected uniform vs expanding | 891 | 0.0149 | [−0.0008, 0.0314] | 0.4732 |
| H2 | Selected exponential vs expanding | 2,241 | 0.0025 | [−0.0126, 0.0197] | 0.7425 |
| H2 | Selected season-geometric vs expanding | 2,253 | 0.0127 | [0.0005, 0.0277] | 0.1258 |
| H2 | Selected linear vs expanding | 1,543 | 0.0172 | [0.0070, 0.0277] | 0.0012 |
| H2 | Selected overall weighting vs expanding | 1,532 | 0.0212 | [0.0086, 0.0339] | 0.0030 |
| H3 | Rolling vs fixed uniform selection | 444 | 0.0040 | [−0.0032, 0.0125] | 0.9281 |
| H3 | Rolling vs fixed exponential selection | 2,299 | −0.0028 | [−0.0148, 0.0056] | 1.0000 |
| H3 | Rolling vs fixed season-geometric selection | 2,126 | −0.0123 | [−0.0270, −0.0007] | 0.2628 |
| H3 | Rolling vs fixed linear selection | 1,218 | 0.0194 | [0.0064, 0.0350] | 0.0530 |
| H3 | Rolling vs fixed overall selection | 881 | 0.0006 | [−0.0023, 0.0034] | 1.0000 |

The selected linear and overall weighting contrasts remain positive after Holm correction in this sensitivity. The linear H3 contrast is near, but above, 0.05 after correction. These are pooled comparisons over available competition-specific paired fixtures; they do not imply that one weighting family is superior to another, and nonsignificance is not equivalence. RPS sensitivity results are available beside Log Loss results.

The primary-versus-sensitivity table shows where point estimates, intervals or adjusted p-values change. Most differences are concentrated in comparisons involving longer histories and H3 sample availability. Some H2 results are unchanged because the WSL selection was unavailable under both analyses or because other competitions dominate the paired sample. Men's forecasts and inference are unchanged and were not refit.

## Deliverables and limitations

- `wsl_validation_oos_predictions.parquet`: complete WSL sensitivity archive, including diagnostics and failures.
- `wsl_training_support_diagnostics.csv` and `failure_reason_diagnostics.csv`: training-depth, team-observation, ESS, cold-start and failure summaries.
- `wsl_chronological_selection_ledger.csv` and `wsl_fixed_rolling_selection_ledger.csv`: reselection and no-leakage records.
- `registered_contrast_effects_and_coverage.csv`, `competition_level_effect_estimates.csv`, `competition_season_effect_estimates.csv` and `bootstrap_inference_flagged_cycle_exclusion.csv`: registered effects and inference.
- `primary_vs_flagged_exclusion_registered_inference.csv`, `wsl_primary_sensitivity_matched_fixtures.csv` and `registered_common_sample_and_temporal_sensitivities.csv`: primary comparison and registered complementary sensitivities.
- `study5_flagged_cycle_exclusion_analysis_v1_0_0.py` and notebook `29_study5_flagged_cycle_exclusion.ipynb`: reproducible analysis.
- `execution_summary.json`, `flagged_cycle_exclusion_completion_record.json` and `artifact_integrity_manifest.json`: execution and integrity records.

Selection and coverage are constrained by WSL’s 132-fixture validation cycle and substantial optimizer/prediction failures. The exclusion changes both fitted histories and which fixtures contribute to paired comparisons; matched-fixture effects and full-denominator coverage are therefore reported separately. The sensitivity is not a causal isolation of season completeness.
