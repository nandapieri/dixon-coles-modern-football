# Cross-League Analysis of Dixon–Coles Predictive Gains

## Main findings

Across the 12 selected competitions, average goals and the frequency of the four Dixon–Coles scorelines showed little association with the primary outcome. More negative validation rho, larger median absolute validation rho, and a larger absolute validation residual contrast were associated with greater test log-loss gains. These directions persisted across the predefined competition exclusions. Coefficient sizes varied with the sample.

Comparison A uses Independent Poisson loss minus Unweighted Dixon–Coles loss. Comparison B uses Unweighted Dixon–Coles loss minus Time-weighted Dixon–Coles loss. Positive differences favor the candidate. A log loss is the primary outcome. A RPS and both B outcomes are secondary. The original expectations were larger gains in lower-scoring leagues and leagues with more four-scoreline outcomes. The full-sample primary coefficients are near zero and point slightly in the opposite direction. Both expected directions appear among the seven additions alone, with modest coefficients. Dependence and probability discrepancies are exploratory alternatives motivated by Task 11. Signed and absolute rho summarize the same underlying fits. [Complete association table](../results/tables/cross_league_analysis/cross_league_associations.csv)

The cells show Pearson / Spearman coefficients for 12 competitions per outcome. All features below were measured before the test period.

| Feature | A log loss | A RPS | B log loss | B RPS |
| --- | ---: | ---: | ---: | ---: |
| Average goals | +0.112 / +0.112 | −0.114 / +0.133 | −0.456 / −0.301 | −0.456 / −0.224 |
| Combined four-scoreline frequency | −0.010 / −0.070 | +0.205 / −0.105 | +0.455 / +0.284 | +0.449 / +0.200 |
| Median signed unweighted rho | −0.743 / −0.608 | −0.694 / −0.608 | +0.098 / +0.179 | +0.089 / +0.193 |
| Median absolute unweighted rho | +0.673 / +0.510 | +0.639 / +0.510 | −0.168 / −0.130 | −0.173 / −0.270 |
| Mean absolute Poisson residual | +0.225 / +0.455 | +0.294 / +0.161 | −0.223 / −0.168 | −0.344 / −0.343 |
| Absolute Dixon–Coles-aligned contrast | +0.563 / +0.573 | +0.749 / +0.601 | −0.158 / −0.357 | −0.098 / −0.434 |

### Descriptive straight-line fits

Each regression summarizes the primary outcome separately. Low-score frequency is in percentage points, probability discrepancies are proportions, and rho is unitless.

| Predictor | Slope | Intercept | R² | n |
| --- | ---: | ---: | ---: | ---: |
| Average goals | +0.00093605 | −0.00100135 | 0.01261 | 12 |
| Four-scoreline frequency | −0.00000367 | +0.00165540 | 0.00010 | 12 |
| Median absolute validation rho | +0.03876431 | −0.00099817 | 0.45323 | 12 |
| Mean absolute validation Poisson residual | +0.07908966 | +0.00026252 | 0.05052 | 12 |

Figure 3 uses the absolute value of the signed validation median. The regression and association tables use the median of the per-date absolute estimates. The definitions differ for Premier League because its estimates span zero. [Regression table](../results/tables/cross_league_analysis/descriptive_regression_results.csv)

### Temporal weighting

Comparison B has a different descriptive pattern. Fewer goals and more four-scoreline outcomes were associated with larger weighted-model log-loss gains, with smaller rank coefficients. Among the ten positive-decay competitions, the Pearson / Spearman coefficients were −0.457 / −0.285 for average goals and +0.444 / +0.285 for low-score frequency. The decay itself gave −0.039 / +0.033, finite half-life gave −0.158 / −0.033, and validation gain from weighting gave −0.147 / +0.358. The test-period reduction in mean absolute low-score discrepancy moved in the opposite direction from the test B gain (−0.463 / −0.628, retrospective). The contrast with Comparison A motivates a distinct question about temporal weighting.

Primeira Liga and Eredivisie selected zero decay. Their weighted and unweighted forecasts had identical statuses and outcome probabilities in validation and test, and identical available test exact-score probabilities. Both have infinite half-life and zero weighting gain. Finite half-life associations use only positive decays.

## Sensitivity and coverage

| Predictor | All 12 | No Argentina | No Bundesliga | Neither | Seven additions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Average goals | +0.112 / +0.112 | +0.295 / +0.327 | −0.164 / −0.073 | +0.032 / +0.212 | −0.192 / −0.143 |
| Four-scoreline frequency | −0.010 / −0.070 | −0.184 / −0.273 | +0.239 / +0.127 | +0.056 / −0.139 | +0.280 / +0.214 |
| Median signed rho | −0.743 / −0.608 | −0.744 / −0.573 | −0.646 / −0.500 | −0.628 / −0.442 | −0.801 / −0.821 |
| Median absolute rho | +0.673 / +0.510 | +0.677 / +0.445 | +0.530 / +0.373 | +0.505 / +0.273 | +0.761 / +0.714 |
| Poisson mean absolute residual | +0.225 / +0.455 | +0.140 / +0.418 | +0.323 / +0.518 | +0.218 / +0.455 | +0.411 / +0.607 |
| Absolute residual contrast | +0.563 / +0.573 | +0.515 / +0.464 | +0.663 / +0.527 | +0.600 / +0.370 | +0.721 / +0.679 |

Leaving out Bundesliga reversed both scoring associations, while leaving out Serie B moved their coefficients in the opposite direction. The Pearson coefficient for four-scoreline share changed sign in six of 12 leave-one-out analyses, and its Spearman coefficient changed sign in two. Neither coefficient changed sign for any of the four dependence and discrepancy features. For median absolute rho, the leave-one-out Pearson range was +0.530 to +0.778, with Bundesliga and Premier League at the endpoints. For the absolute residual contrast it was +0.320 to +0.722, with Serie B and 2. Bundesliga at the endpoints. [Leave-one-out](../results/tables/cross_league_analysis/leave_one_competition_out.csv)

Moving from the pairwise to the three-model common sample preserved the signs of both coefficients for all six primary features. Bundesliga's Comparison A log-loss gain rose from +0.00551 to +0.00671 as its sample fell from 274 to 249 matches. The absolute residual contrast's Pearson coefficient fell from +0.563 to +0.520. The A gain was negatively associated with pairwise coverage (Pearson −0.616, Spearman −0.585) and unweighted Dixon–Coles coverage (−0.527, −0.445). Poisson coverage (−0.285, −0.240) and the difference in coverage (−0.265, −0.226) had smaller associations. Bundesliga's pairwise coverage was 89.54% and Argentina's was 92.93%. Optimizer failures and previously unseen teams explain missing predictions in these competitions. The resulting cohorts may differ systematically from eligible fixtures. [Coverage sensitivity](../results/tables/cross_league_analysis/coverage_sensitivity.csv) · [Task 11 fit diagnostics](../results/tables/extended_evaluation/optimization_diagnostics.csv)

Equal-weight averages within each of the eight countries yielded Pearson / Spearman coefficients of +0.020 / −0.095 for scoring intensity, +0.065 / +0.095 for four-scoreline frequency, −0.802 / −0.667 for signed rho, +0.603 / +0.595 for median absolute rho, +0.215 / +0.143 for average Poisson discrepancy, and +0.769 / +0.786 for the absolute contrast. This changes the unit of analysis and reduces the number of observations. Shared institutions, clubs and seasonal conditions can still produce dependence between competitions. [Country summaries](../results/tables/cross_league_analysis/country_level_sensitivity.csv)

## Low-score probability redistribution

On three-model common exact-score samples, Unweighted Dixon–Coles reduced the absolute discrepancy relative to Poisson in **6 of 12** competitions for 0–0, **8 of 12** for 1–1, **6 of 12** for 1–0, and **9 of 12** for 0–1. It reduced the combined-event discrepancy in four. The isolated fixed-rate calculation preserved combined probability mass in every competition within numerical tolerance. At fixed scoring rates, negative rho shifts mass from low-scoring wins toward 0–0 and 1–1. Positive rho reverses the direction. Combined-event differences between independently fitted Poisson and Dixon–Coles can arise from differently estimated home and away scoring rates. [Observed, fitted and fixed-rate probabilities](../results/tables/cross_league_analysis/low_score_redistribution.csv)

## Argentina

| Competition | Goals | Four-scoreline share | Validation signed rho | Poisson mean abs. residual | Signed contrast | Test A log-loss gain | Pairwise coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Argentina | 2.22 | 49.16% | −0.0769 | 0.0243 | +0.0131 | +0.00362 | 92.93% |
| Segunda División | 2.25 | 47.84% | −0.0394 | 0.0147 | −0.0028 | −0.00113 | 99.57% |
| Serie B | 2.44 | 44.11% | −0.1216 | 0.0158 | +0.0158 | +0.00601 | 99.47% |
| La Liga | 2.56 | 42.00% | −0.0392 | 0.0256 | −0.0034 | +0.00102 | 99.74% |
| Bundesliga | 3.14 | 29.08% | −0.1509 | 0.0135 | +0.0062 | +0.00551 | 89.54% |

Segunda División had nearly the same scoring profile and lost ground under the unweighted correction. Serie B and Bundesliga had lower four-scoreline shares, more negative rho, and larger positive log-loss gains. La Liga had a slightly larger average Poisson residual but a small negative aligned contrast and a smaller gain. Argentina's result fits the dependence and directional-discrepancy explanations more closely than a simple frequency explanation. The comparisons are descriptive and cover different match samples. Time weighting increased Argentina's pairwise test log loss by 0.00309, while it improved Segunda División's by 0.01439.

Argentina's calendar-year sample spans league and cup formats, knockout games and some neutral venues under a common fitted home effect. Poisson failed to converge on 15 Argentine test dates and two other fixtures involved unseen teams. The paired score represents 473 of 509 eligible fixtures. In the exact-score common sample, Unweighted Dixon–Coles narrowed all four individual discrepancies. The combined share was 53.28% observed, 49.93% under Poisson and 49.92% under unweighted Dixon–Coles. [Case study data](../results/tables/cross_league_analysis/argentina_case_study.csv) · [Tournament and venue notes](extended_model_evaluation.md#argentinas-competition-and-team-structure)

## Provenance and safeguards

- **Scoring features.** Task 10's pre-test profiles supply match-weighted total, home and away goals, draw and under-2.5 rates, each scoreline rate and their sum from July 2020 through June 2025. Profile frequencies are in percent.
- **Validation rho.** Successful date-wise fits from 1 July 2024 through 30 June 2025 contribute one estimate each. The seven additions use Task 11's fit history. The original five were replayed for Poisson, unweighted Dixon–Coles and their frozen weighted configuration because the archives lacked fitted parameters and exact scores. Summaries distinguish signed median, median absolute value, IQR and shares above and below zero. Test rho uses Task 11's July 2025–June 2026 history and is retrospective.
- **Validation Poisson discrepancies.** Task 11's cache retained outcome probabilities but lacked the four scoreline probabilities, so Poisson was replayed in all 12 competitions. Validation replays matched archived outcome probabilities, statuses and training fingerprints exactly. Residuals are observed frequency minus the mean probability on the original common validation grid cohort, totaling 4,530 fixtures. Mean absolute and root mean squared residual weight each scoreline equally. The combined residual sums the four, and the contrast is (r00 + r11 − r10 − r01) / 4. Test measures come from the Task 11 three-model exact-score intersection and are retrospective. Validation discrepancies from weighted versus unweighted exact scores were unavailable uniformly and the cross-league change uses test diagnostics.
- **Decay and validation gain.** Task 11's selected daily decay and half-life are fixed. Validation weighting gains are baseline loss minus selected weighted loss on the same candidate-grid intersection in each league. The rho shift is the weighted minus unweighted median. Test-period discrepancy changes compare the equal-cell mean absolute errors of those models.
- **Performance and coverage.** Task 11 forecasts run from July 2025 through June 2026. Pairwise log loss and RPS were recalculated from matching fixture IDs and reconciled with archived deltas. Relative gains divide by the pairwise baseline loss. The common-three analysis uses fixtures valid for all three models. Coverage divides valid predictions by eligible fixtures, including an explicit pairwise denominator.
- **Associations.** Each competition has equal weight in the primary analysis. Pearson uses valid finite pairs, and Spearman assigns average ranks to ties. Constant or insufficient pairs yield undefined coefficients. All 12 competitions have all six primary features. The sample was deliberately selected to span scoring profiles.

## Reproduction and follow-up

Run [notebook 09](../notebooks/09_cross_league_analysis.ipynb) with the project environment. It uses the original five validation predictions and Task 11's local completed cache, with verified replay checkpoints under data/processed/cross_league_validation_cache/. It generates nine tables and seven 300 dpi figures. [Tables](../results/tables/cross_league_analysis/) · [Figures](../results/figures/cross_league_analysis/)

The notebook executed successfully. The full automated suite passed **131 tests**. Six existing dependency deprecation warnings came from penaltyblog reshaping NumPy arrays. Hashes of the Task 10 and Task 11 input artifacts matched before and after the analysis.

Formal assessment in Task 13 can retain scoring intensity and four-scoreline frequency as the original hypotheses, alongside signed and median absolute validation rho and the validation Poisson residual contrast as exploratory hypotheses. Coverage-sensitive Bundesliga and Argentina results, prior exposure of the original five leagues, and country dependence matter for that assessment. The distinct pattern for temporal weighting warrants separate treatment.
