# Study 3 · International cross-league analysis

Task 18 · 16 December 2026 · [Protocol 1.0.0](study3_research_protocol.md). The 19 new leagues had a match-weighted correction gain of 0.001117 in test log loss. The share of low scores varied from 28.48% to 50.95%, yet the correlation between that share and the gain was **+0.000817**. Average performance and the variation in gains between leagues answer different questions.

## Frozen observations

The 19 competitions contribute 20,153 development, 5,165 validation and 5,215 test matches. There are 41,320 validation and 15,645 test forecast records including failures. Exactly 4,921 validation IDs have successful forecasts from all eight configurations. Comparison A uses the 5,127 successful Poisson and unweighted Dixon–Coles pairs. B uses the 5,124 successful unweighted and weighted DC pairs. All three are available on 5,124 IDs. Gains subtract candidate loss from baseline loss on matching IDs. Three additional A pairs in UAE explain the difference.

The [feature table](../results/tables/international_cross_league_analysis/international_competition_features.csv) has one row per league. It preserves the archived development-plus-validation profiles, validation fit-date summaries, eight-way residuals and selected parameters at source precision. Frequencies are percentages, residuals are proportions, decay is daily and half-lives are days. The aligned contrast is (r00 + r11 − r10 − r01)/4. Median absolute rho uses absolute values before taking the median. No test-period feature enters the hypothesis predictors. All 19 rows are complete for H1–H6.

## Associations

Each cell gives Pearson / Spearman. The slope and intercept are for gain on a single feature in its original units. The [regressions](../results/tables/international_cross_league_analysis/international_descriptive_regressions.csv) contain full precision for both metrics.

|Question|Log loss|RPS|Log-loss R²|
|---|---:|---:|---:|
|H1 · Four cells and A|+0.001 / +0.046|−0.090 / −0.051|0.000001|
|H2 · Signed rho and A|+0.011 / −0.004|+0.114 / 0.000|0.000128|
|H3 · Median absolute rho and A|−0.111 / −0.144|−0.212 / −0.128|0.012225|
|H4 · Absolute residual contrast and A|+0.063 / +0.168|+0.132 / +0.168|0.003916|
|H5 · Goals and B|−0.214 / −0.133|−0.231 / −0.150|0.045757|
|H6 · Four cells and B|+0.178 / +0.091|+0.182 / +0.095|0.031757|

H1 has no directional prediction. Its point estimate is below the descriptive +0.30 benchmark. Assessing compatibility with that benchmark requires later uncertainty analysis. H2 changes sign between statistics near zero. H3 runs opposite the expected positive direction. H4–H6 follow expected directions with smaller magnitudes than in Europe. The Task 15 correlation of −0.991 between the two scoring measures makes H5 and H6 closely related. Each has its own one-feature regression. There is no joint fit or replication verdict.

![H1 and the 19 observed leagues](../results/figures/international_cross_league_analysis/02_h1.png)

### Exploratory associations

[Exploratory results](../results/tables/international_cross_league_analysis/international_exploratory_associations.csv) give Pearson / Spearman against A log-loss gain of −0.014 / −0.018 for goals, +0.079 / −0.019 for draw share, +0.151 / +0.196 for Poisson MAE and +0.230 / +0.333 for RMSE. Against B they are +0.339 / +0.374 for selected decay, −0.309 / −0.250 for finite half-life and +0.242 / +0.398 for validation weighting gain. Finite half-life drops only K2 and Qatar (17 observations). Other relationships use all 19. Missing or infinite pairs are listed, and constant inputs or fewer than three pairs give undefined estimates. Rank ties receive average ranks.

For Study 4 the cycle SD of goals gives −0.152 / −0.065 against B. The cycle SD of four-cell frequency gives +0.140 / +0.254. These descriptive results do not define new hypotheses or change weighting choices.

## Availability

[Composition by availability](../results/tables/international_cross_league_analysis/prediction_availability_comparison.csv) preserves date spans, stages, distinct teams, prior appearances, H/D/A, goals and individual scorelines. Each fixture counts once despite multiple unsuccessful configurations.

|League|Common validation|Excluded|Whole dates lost|Goals included / excluded|Four cells included / excluded|Draws included / excluded|
|---|---:|---:|---:|---:|---:|---:|
|K2|127/234 (54.27%)|107|41|2.59 / 2.68|45.67 / 36.45%|31.50 / 28.04%|
|Qatar|91/132 (68.94%)|41|15|3.33 / 3.39|28.57 / 19.51%|14.29 / 19.51%|
|UAE|139/182 (76.37%)|43|15|3.06 / 3.65|27.34 / 30.23%|22.30 / 20.93%|

The [date, stage and team counts](../results/tables/international_cross_league_analysis/availability_by_date_team_stage.csv) show 41, 16 and 16 affected dates respectively. All 13, 12 and 14 teams in each league appeared on both sides of the split. These matches all belong to regular rounds. Busan I Park lost 20 of 36 appearances, Al-Duhail eight of 22 and Ajman seven of 26. The average of the two sides’ smaller prior appearance counts was 82.6 versus 91.4 in K2, 75.3 versus 71.7 in Qatar and 84.8 versus 84.2 in UAE. In each league one match involved an unseen side. The other exclusions reflect iteration limits on at least one configuration. [Failure counts by configuration](../results/tables/international_cross_league_analysis/validation_failure_reasons.csv) overlap across models.

Exploratory Pearson estimates for validation coverage versus selected decay, MAE, RMSE, signed contrast, absolute contrast and B gain are +0.473, −0.433, −0.405, +0.028, −0.407 and +0.354. Test pair coverage versus the corresponding gains gives −0.431 for A and +0.363 for B. Coverage and selection share underlying forecast records. These patterns cannot identify causal effects. No forecasts were filled in.

## Prespecified reuse of predictions

The [sensitivity table](../results/tables/international_cross_league_analysis/international_sensitivity_analysis.csv) lists cohort membership, denominators, both weighting schemes, the unit mean, changes and status for 604 metric–hypothesis rows. All applicable statistics were defined. Omissions below use Pearson with paired log-loss gains.

|Restriction|A / B matched fixtures|H1|H2|H3|H4|H5|H6|
|---|---:|---:|---:|---:|---:|---:|---:|
|Primary|5,127 / 5,124|.001|.011|−.111|.063|−.214|.178|
|Remove five volume flags|4,352 / 4,352|−.499|.078|−.113|.240|.167|−.170|
|Remove India|5,044 / 5,041|.045|−.037|−.055|.055|−.184|.154|
|Top divisions|4,147 / 4,144|.011|−.017|−.094|.069|−.419|.385|
|Three-way IDs|5,124 / 5,124|−.004|.012|−.112|.058|−.214|.178|
|At least 95% pair coverage|4,816 / 4,813|.017|−.025|−.064|−.027|−.213|.180|
|Remove final groups|5,026 / 5,023|.008|−.035|−.059|.050|−.209|.175|
|Equal jurisdictions|5,127 / 5,124|.015|.033|−.136|.032|−.350|.316|
|Positive decay only|— / 4,764|—|—|—|—|−.176|.143|

Removing K2, Qatar, UAE, India and Australia simultaneously changes H1 and reverses the signs of both weighting relationships. India alone produces smaller changes. This demonstrates sensitivity to composition. It supplies no basis to revise the approved sample. The 95% test restriction omits India and K2 from each comparison. Removing 101 final-group fixtures leaves 5,114 eligible. All test venue_context values are unknown, so the venue restriction leaves the sample unchanged. Neither restriction alters training. Equal-league weighting changes pooled estimates only. No common calendar interval exists.

|Log loss|League omission range|Jurisdiction omission range|Region omission range|Largest league / jurisdiction shift|
|---|---:|---:|---:|---|
|H1|−.173 to .095|−.173 to .148|−.116 to .163|Qatar|
|H2|−.161 to .137|−.161 to .137|−.296 to .184|Morocco|
|H3|−.227 to .044|−.227 to .044|−.292 to .182|Morocco|
|H4|−.066 to .409|−.066 to .409|−.004 to .387|Qatar|
|H5|−.319 to −.002|−.365 to −.002|−.376 to −.028|Morocco|
|H6|−.076 to .284|−.076 to .322|−.055 to .347|Morocco|

Omitting Africa moves H1, H5 and H6 most among region omissions. Omitting Asia moves H2–H4 most. The [influence table](../results/tables/international_cross_league_analysis/omission_influence.csv) reports both statistics and losses. Ranges are extrema across specified omissions.

## Retrospective scoreline diagnostics

All models share 5,124 test IDs. Percentages below use match weights. The last column counts leagues where DC reduced the absolute discrepancy relative to Poisson.

|Cell|Observed|Poisson|DC|Weighted DC|Narrower / 19|
|---|---:|---:|---:|---:|---:|
|0–0|7.16|8.20|8.57|8.34|7|
|1–0|11.01|10.82|10.44|10.48|8|
|0–1|8.59|8.71|8.33|8.44|11|
|1–1|12.90|11.42|11.81|11.40|12|
|Combined|39.66|39.15|39.14|38.66|6|

The [cell decomposition](../results/tables/international_cross_league_analysis/international_low_score_redistribution.csv) separates the change in the fixed-rate correction from the difference between rho-off probabilities at fitted rates. The direct DC change averaged +0.385 percentage points in each diagonal cell and −0.385 in each off-diagonal cell. The maximum archived raw combined error was 3.33 × 10⁻¹⁶, below 10⁻¹². The combined DC change of −0.0014 percentage points comes from fitted rates and normalization. Across leagues the absolute pre-test contrast had Pearson +0.219 with retrospective absolute Poisson contrast and +0.211 with the reduction in four-cell mean absolute discrepancy. Low-score prevalence alone cannot diagnose dependence or calibration.
