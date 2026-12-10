# European scoring environments and Dixon–Coles predictive gains

Across the 11 European competitions, the pre-test frequency of the four Dixon–Coles scorelines had a Pearson correlation of **−0.184** and a Spearman correlation of **−0.273** with the 2025/26 Comparison A log loss gain. The primary hypothesis predicts a positive association. The six new competitions gave mixed directions across the two coefficients. These are descriptive results for the fixed Study 2 sample. [Scope decision and fixed sample](research_scope_decision.md)

## Fixtures, coverage and loss

The sample contains 11 competitions from seven countries, 20,542 pre-test profile matches and 4,064 eligible test fixtures. The 2024/25 validation-grid cohorts contain 3,967 common fixtures across the European competitions.

| Test cohort | Successful or common fixtures | Share of eligible |
| --- | ---: | ---: |
| Independent Poisson | 4,050 | 99.66% |
| Unweighted Dixon–Coles | 4,012 | 98.72% |
| Time-weighted Dixon–Coles | 4,024 | 99.02% |
| Comparison A pairwise | 4,012 | 98.72% |
| Comparison B pairwise | 3,987 | 98.11% |
| Three-model common | 3,987 | 98.11% |

Comparison A uses Independent Poisson minus unweighted Dixon–Coles. Comparison B uses unweighted minus time-weighted Dixon–Coles. Delta equals baseline loss minus candidate loss, so positive values favor the candidate. A log loss on the pairwise sample is the primary outcome. A RPS and both B metrics are secondary. Test predictions run from July 2025 through June 2026.

| Cohort | Comparison and metric | Match-weighted gain | Equal-competition gain |
| --- | --- | ---: | ---: |
| Pairwise | A log loss | +0.001224 | +0.001326 |
| Pairwise | A RPS | +0.000103 | +0.000110 |
| Pairwise | B log loss | +0.003353 | +0.002669 |
| Pairwise | B RPS | +0.001427 | +0.001165 |
| Common three | A log loss | +0.001272 | +0.001435 |
| Common three | A RPS | +0.000112 | +0.000124 |
| Common three | B log loss | +0.003353 | +0.002669 |
| Common three | B RPS | +0.001427 | +0.001165 |

The match-weighted gain weights each competition by the number of jointly successful fixtures in that comparison and cohort. The equal-competition gain gives each competition the same weight. Relative pooled gains divide the pooled loss difference by the pooled baseline loss. Comparison B’s pairwise and common-three cohorts coincide in Europe. The performance table gives losses, counts, coverage and failure reasons by competition and model pair. [Competition performance](../results/tables/european_cross_league_analysis/european_model_performance.csv) · [Pooled losses](../results/tables/european_cross_league_analysis/european_pooled_descriptive_results.csv)

## Research questions and descriptive associations

1. **Scoring intensity.** Does Dixon–Coles improve more where average goals are lower? The full European A log loss coefficients point toward larger gains where scoring is higher.
2. **Four-scoreline frequency.** Does Dixon–Coles improve more where the corrected scorelines are more frequent? The full European coefficients point in the opposite direction to the primary hypothesis.
3. **Goal dependence.** Is estimated dependence associated with predictive gains? More negative signed rho and larger median absolute rho accompany larger A gains. The two summaries describe the same fitted parameters.
4. **Poisson discrepancies.** Are low-score probability discrepancies associated with predictive gains? The magnitude of the aligned contrast has larger coefficients than the mean absolute residual for A log loss.
5. **Temporal weighting.** Are weighting gains associated with scoring characteristics? Comparison B log loss gains were larger in lower-scoring competitions and where four-scoreline outcomes were more frequent.

Each cell gives Pearson / Spearman for 11 competitions. All six predictors were measured before the test period.

| Predictor | A log loss | A RPS | B log loss | B RPS |
| --- | ---: | ---: | ---: | ---: |
| Average goals | +0.295 / +0.327 | +0.151 / +0.455 | −0.769 / −0.693 | −0.746 / −0.592 |
| Four-scoreline frequency | −0.184 / −0.273 | −0.051 / −0.418 | +0.793 / +0.670 | +0.761 / +0.560 |
| Median signed unweighted rho | −0.744 / −0.573 | −0.727 / −0.609 | +0.063 / +0.114 | +0.056 / +0.132 |
| Median absolute unweighted rho | +0.677 / +0.445 | +0.677 / +0.482 | −0.148 / −0.050 | −0.154 / −0.232 |
| Mean absolute Poisson residual | +0.140 / +0.418 | +0.148 / +0.036 | −0.110 / −0.032 | −0.258 / −0.232 |
| Absolute Dixon–Coles-aligned contrast | +0.515 / +0.464 | +0.684 / +0.482 | −0.006 / −0.246 | +0.051 / −0.355 |

The descriptive regressions use separate equal-weight straight-line fits with an intercept, as in Task 12. Each has 11 valid observations. Four-scoreline frequency is in percentage points, rho is unitless, and residuals are proportions.

| Predictor | Slope | Intercept | R² |
| --- | ---: | ---: | ---: |
| Average goals | +0.002736 | −0.006154 | 0.0869 |
| Four-scoreline frequency | −0.000076 | +0.004103 | 0.0339 |
| Median signed unweighted rho | −0.033569 | −0.000542 | 0.5541 |
| Median absolute unweighted rho | +0.037708 | −0.001080 | 0.4581 |
| Mean absolute Poisson residual | +0.051152 | +0.000554 | 0.0196 |
| Absolute Dixon–Coles-aligned contrast | +0.297285 | −0.000417 | 0.2649 |

All 11 competitions have the six pre-test predictors and retrospective counterparts. Scoring profiles cover July 2020–June 2025. Rho summaries use successful date-wise validation fits from July 2024–June 2025. Validation Poisson residuals are observed frequencies minus mean forecast probabilities on the Task 11 candidate-grid common validation cohort, using the exact scores recovered by Task 12. The directional contrast is (r00 + r11 − r10 − r01) / 4. The primary association table uses its absolute magnitude to match Task 12. Signed contrasts and individual residuals are retained in the features. Pearson and Spearman use finite pairs, with midranks for ties. The test-period rho and Poisson summaries and the weighting discrepancy change are retrospective.

Primeira Liga and Eredivisie selected zero decay with identical weighted and unweighted forecasts. Their half-lives are infinite and are explicitly excluded from finite half-life associations. Among the nine positive-decay competitions, goals and four-scoreline frequency had Pearson / Spearman coefficients of −0.822 / −0.767 and +0.823 / +0.767 with B log loss gain. The selected decay had −0.068 / +0.071, finite half-life −0.217 / −0.071, and validation gain from weighting −0.242 / +0.167. Uniform validation exact-score discrepancy changes from weighting were unavailable in Task 12. The retrospective test-period change had coefficients of −0.337 / −0.516. Zero-decay verification fields apply only to the two zero-decay competitions. [Features](../results/tables/european_cross_league_analysis/european_competition_features.csv) · [Associations and missing units](../results/tables/european_cross_league_analysis/european_cross_league_associations.csv) · [Regressions](../results/tables/european_cross_league_analysis/european_descriptive_regressions.csv)

## Sensitivity

Coefficients below relate the six predictors to A log loss. The new-six analysis is particularly relevant because these leagues had not featured in the original five-competition evaluation.

| Predictor | All 11 | No Bundesliga | Original five | New six | Common three |
| --- | ---: | ---: | ---: | ---: | ---: |
| Average goals | +0.295 / +0.327 | +0.032 / +0.212 | +0.841 / +0.700 | −0.005 / +0.257 | +0.337 / +0.409 |
| Four-scoreline frequency | −0.184 / −0.273 | +0.056 / −0.139 | −0.691 / −0.700 | +0.103 / −0.143 | −0.224 / −0.355 |
| Signed rho | −0.744 / −0.573 | −0.628 / −0.442 | −0.636 / 0.000 | −0.791 / −0.714 | −0.760 / −0.582 |
| Median absolute rho | +0.677 / +0.445 | +0.505 / +0.273 | +0.640 / 0.000 | +0.756 / +0.543 | +0.708 / +0.455 |
| Poisson mean absolute residual | +0.140 / +0.418 | +0.218 / +0.455 | −0.155 / +0.200 | +0.293 / +0.543 | +0.119 / +0.400 |
| Absolute aligned contrast | +0.515 / +0.464 | +0.600 / +0.370 | +0.491 / +0.100 | +0.673 / +0.486 | +0.477 / +0.445 |

- **Leave one out.** Omitting Bundesliga or Segunda División made the primary Pearson coefficient slightly positive. Spearman stayed negative across all omissions. Omitting Serie B shifted scoring coefficients the most and reduced Pearson for the absolute residual contrast from +0.515 to +0.093. Omitting Bundesliga shifted both rho Pearson coefficients the most. Omitting 2. Bundesliga shifted contrast Spearman the most. [Subset and cohort comparisons](../results/tables/european_cross_league_analysis/european_sensitivity_analysis.csv) · [Leave-one-out results](../results/tables/european_cross_league_analysis/european_leave_one_competition_out.csv)
- **Common sample.** All six A log loss associations kept both coefficient directions. Bundesliga’s A gain went from +0.00551 on 274 fixtures to +0.00671 on 249. The common-three cohort removes a further 25 Bundesliga fixtures from Comparison A.
- **Coverage.** Bundesliga unweighted and weighted Dixon–Coles each failed to converge on 10 test dates, affecting 31 and 25 fixtures respectively. Each model also missed one eligible match involving an unseen team. A pairwise coverage was 89.54% and common-three coverage was 81.37%. Every other competition had at least 98.68% A pairwise and common-three coverage. A pairwise coverage was associated with A gains at −0.578 / −0.515, falling to −0.322 / −0.413 in magnitude without Bundesliga. These cohorts may differ systematically from eligible fixtures. [Coverage sensitivity](../results/tables/european_cross_league_analysis/european_coverage_sensitivity.csv) · [Fit diagnostics](../results/tables/extended_evaluation/optimization_diagnostics.csv)
- **Country means.** Taking equal-weight means of competitions within each country gives seven observations. A log loss coefficients are +0.474 / +0.357 for goals, −0.384 / −0.357 for four-scoreline frequency, −0.827 / −0.786 for signed rho, +0.615 / +0.679 for median absolute rho, +0.021 / −0.179 for Poisson mean absolute residual, and +0.698 / +0.679 for the absolute contrast. Competitions within a country can share clubs, institutions and seasonal conditions. Averaging changes the unit of analysis and leaves dependence considerations for Task 13. [Country means and coefficients](../results/tables/european_cross_league_analysis/european_country_level_sensitivity.csv)

## Redistribution of low-score probability

On the three-model common exact-score sample, independently fitted unweighted Dixon–Coles narrowed the absolute observed-versus-forecast discrepancy relative to Poisson in **5 of 11** competitions for 0–0, **5 of 11** for 1–0, **8 of 11** for 0–1, and **7 of 11** for 1–1. The combined-event gap narrowed in four competitions.

At fixed fitted home and away scoring rates, the Dixon–Coles correction adds equal probability to 0–0 and 1–1 and subtracts it from 1–0 and 0–1 when rho is negative. Positive rho reverses the shifts. The combined mass is conserved algebraically and verified within 10⁻¹² across competitions for both Dixon–Coles variants. Independently fitted Poisson and Dixon–Coles can estimate different scoring rates, which permits differences in their combined mass. [Scoreline-level diagnostics](../results/tables/european_cross_league_analysis/european_low_score_redistribution.csv)

## Illustrative European case study

Rho columns are unweighted medians. Poisson MAE and signed contrast use validation exact scores. Coverage and log loss gains are pairwise.

| Competition | Pre-test goals | Four-scoreline share | Validation rho | Test rho | Validation Poisson MAE | Signed contrast | Test A gain | Test B gain | A coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Segunda División | 2.25 | 47.84% | −0.0395 | −0.0302 | 0.0147 | −0.0028 | −0.00113 | +0.01439 | 99.57% |
| Serie B | 2.44 | 44.11% | −0.1216 | −0.1232 | 0.0158 | +0.0158 | +0.00601 | +0.00639 | 99.47% |
| La Liga | 2.56 | 42.00% | −0.0392 | −0.0285 | 0.0256 | −0.0034 | +0.00102 | +0.00321 | 99.74% |
| Bundesliga | 3.14 | 29.08% | −0.1509 | −0.1339 | 0.0135 | +0.0062 | +0.00551 | −0.00013 | 89.54% |

Serie B and La Liga were only 0.12 goals per match and 2.11 percentage points apart, yet Serie B showed a larger gain alongside more negative rho and a positive aligned residual. La Liga had the largest mean absolute residual of the four and a small negative aligned contrast, illustrating that total discrepancy and redistribution in the Dixon–Coles direction can differ. Serie B and Bundesliga had similar gains despite a 15-point difference in four-scoreline share. Both had more negative rho and positive aligned residuals, while Bundesliga’s test gain came from a substantially smaller fraction of its eligible fixtures. These contrasts illustrate how a profile summarized by goals and frequency can coexist with different directional discrepancies, fitted dependence and forecast coverage. The competitions were selected after their results were examined, so the case study is exploratory and descriptive. [Case-study table](../results/tables/european_cross_league_analysis/european_comparative_case_study.csv) · [Archived Argentine case](cross_league_analysis.md#argentina)

## Supplementary scope comparison

Moving from 12 to 11 competitions shifted A log loss goals coefficients from +0.112 / +0.112 to +0.295 / +0.327 and four-scoreline frequency from −0.010 / −0.070 to −0.184 / −0.273. Signed rho moved from −0.743 / −0.608 to −0.744 / −0.573, median absolute rho from +0.673 / +0.510 to +0.677 / +0.445, Poisson MAE from +0.225 / +0.455 to +0.140 / +0.418, and absolute contrast from +0.563 / +0.573 to +0.515 / +0.464. A log loss directions were retained. Secondary Pearson directions changed for A RPS with goals and four-scoreline share, and B RPS with the aligned contrast. The latter coefficients are close to zero in both samples.

The goals slope moved from +0.000936 to +0.002736 per goal and the frequency slope from −0.00000367 to about −0.000076 per percentage point. The comparison table marks which four regressions appeared in Task 12 and adds like-for-like archived-sample fits for signed rho and the aligned contrast. For frequency, Pearson sign flips fell from six of 12 omissions to two of 11, and Spearman flips from two to zero. Bundesliga’s omission moved both scoring Pearson coefficients most in the original scope. Serie B’s omission moved them most in Europe and produced the largest reduction in aligned-contrast Pearson in both scopes. Pairwise A log loss gains fell from +0.001476 to +0.001224 match-weighted and from +0.001517 to +0.001326 equal-competition. Pairwise B log loss gains rose from +0.002626 to +0.003353 and from +0.002189 to +0.002669, respectively. Study 2 retains its fixed sample regardless of these differences. [Supplementary table](../results/tables/european_cross_league_analysis/geographical_scope_comparison.csv) · [Supplementary figure](../results/figures/european_cross_league_analysis/S01_geographical_scope_comparison.png)

## Task 13 handover

- Use the 11 competition codes **E0, SP1, D1, I1, F1, SP2, I2, P1, E2, N1, D2**. [Fixed sample and research chronology](research_scope_decision.md)
- Keep the primary hypothesis that Dixon–Coles improves more where the corrected scorelines are more frequent. Use `dc_low_score_pct` as the explanatory variable and `A_log_loss_delta` as the pairwise primary outcome, measured as Independent Poisson minus unweighted Dixon–Coles test log loss. Average goals remains the related original scoring-intensity question. Signed and absolute rho, the Poisson residual summaries and temporal weighting are secondary exploratory relationships. [Competition-level inputs](../results/tables/european_cross_league_analysis/european_competition_features.csv)
- Read the Task 11 test prediction archive and filter to the fixed codes. Join by `league` and `match_id`, retain observed H/D/A and use rows with `status == 'ok'` for each included model. Keep failure rows for eligible denominators and coverage. The original-five validation archive and Task 11’s local evaluation cache at `data/processed/extended_evaluation_cache/run_complete.pkl` remain the upstream validation records. The derived Task 12 validation features are already frozen. [Test predictions](../results/tables/extended_evaluation/test_predictions_extended.csv) · [Original validation predictions](../data/processed/multi_league_validation_predictions.csv) · [Diagnostic provenance](cross_league_analysis.md#provenance-and-safeguards)
- Carry forward the predefined sensitivities for Bundesliga, original five, new six, all individual omissions, pairwise versus three-model cohorts, coverage and country means. Treat 2025/26 diagnostics as retrospective. Account for within-country dependence and for the original five’s prior use in study design. The loss of Bundesliga predictions is concentrated on failed fitting dates and needs explicit handling when defining the estimand and cohort.

## Reproduction

Run notebook 09b with the project Python environment. It reads completed artifacts and uses the Task 12 correlation, regression and redistribution functions. It writes 12 CSVs and eight 300 dpi PNGs, including one supplementary figure. The notebook executed successfully. The automated suite passed 135 tests with six existing dependency deprecation warnings. Task 12B used cached forecasts and diagnostics throughout. SHA-256 checks confirmed that all 3,869 pre-existing files reviewed across the research directories, including the complete Task 12 archive and the Task 10 and 11 outputs, were byte-identical after execution. Independent per-fixture calculations verified all 16 pooled rows, and independent pairwise calculations verified all 108 association rows. [Notebook](../notebooks/09b_european_cross_league_analysis.ipynb) · [Tables](../results/tables/european_cross_league_analysis/) · [Figures](../results/figures/european_cross_league_analysis/)
