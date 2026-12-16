# Study 3 · Statistical analysis plan

Use [Study 2 procedures](study_2_inference_protocol.md) with domestic periods, the frozen international roster and the calendar anchor below. All analyses described here are prospective.

## Paired performance

Use [evaluation](../src/dixon_coles_modern/evaluation.py) and [fixture losses](../src/dixon_coles_modern/inference.py) unchanged. Log loss is −ln of the observed H/D/A probability. RPS averages the squared differences between predicted and observed cumulative probabilities at H and H+D. Use successful Poisson and unweighted DC forecasts for A and successful unweighted and selected DC for B. Recompute both on the secondary three-way intersection. Never subtract losses computed on different IDs.

Report eligible count, model availability, common IDs and count, coverage (100 × available or paired / eligible), both mean losses, gain (baseline minus candidate), relative reduction (100 × gain / baseline, undefined at zero), and positive, negative and exactly zero differences by competition, period, model and comparison as applicable. Preserve zero-decay competitions. Report validation grid coverage separately. Retain all failures in denominators. No imputation. Missing pairs can change composition even with high coverage.

## Pooled uncertainty

Primary estimate is the sum of paired fixture gains divided by total paired matches. The robustness estimate averages league means equally. Within each comparison resample whole occupied Monday–Sunday blocks independently within each league with replacement, drawing its observed number of blocks. Carry paired differences and counts together. Recompute both estimands from resampled sums and counts. Use the same draws across metrics. Sort codes and blocks ascending, reset NumPy default_rng for each procedure and variant per [seed registry](../results/tables/study3_protocol/random_seed_registry.csv). Use 10,000 draws and linear percentile pointwise 95% intervals. Flag fewer than ten occupied blocks in a league. Center the pooled bootstrap draws by subtracting the observed estimate. Use (1 + number with absolute centered value ≥ absolute observed minus 1e−14 × max(1, absolute observed)) / 10001, two-sided. Preserve league heterogeneity.

## Association uncertainty

Use league rows with defined predictors and gains. Report identities and reasons for missing rows. Stop for review if primary data are materially incomplete. Pearson is primary. Spearman uses average ranks. Report descriptive univariate least-squares slope, intercept and R² on the original scales. Compute percentile intervals for both correlations and slope by resampling n whole feature–gain pairs with replacement 10,000 times. Also report conditional intervals using the same within-league weekly gain replicates with features fixed. These condition on observed competitions and omit feature estimation uncertainty, including estimated dependence and residuals. Count and exclude degenerate draws per statistic, report effective counts, and mark empty intervals or constant-input correlations undefined.

Permute whole gains across fixed features. Following [European resampling](../src/dixon_coles_modern/european_resampling.py), enumerate through eight units inclusive, using exact tail proportions. Otherwise use 100,000 uniform permutations and the plus-one correction. Count absolute correlations at least as large as observed minus 1e−14, using the same indices for both statistics. No p-values for descriptive regressions. Cluster and omission checks address imperfect exchangeability and independence due to related divisions, shared teams, overlapping calendars and regional structures. These 19 selected competitions cannot represent a random world sample.

## Multiplicity

All tests use two sides and alpha .05. [Nine families](../results/tables/study3_protocol/statistical_test_families.csv) separate performance and association questions. Holm adjusts A and B together for primary match-weighted log loss. Apply separate two-test Holm families for equal-weight log loss and each weighting of RPS. Pearson log-loss H1 stands alone. Apply one Holm adjustment across H2–H6. Apply separate six-test Holm adjustments for Spearman log loss, Pearson RPS and Spearman RPS. Maintain planned family sizes for undefined tests, reserving their slots as p=1 for adjustment only while reporting undefined results. Show raw and adjusted p-values alongside pointwise intervals. Sensitivity estimates and exploratory analyses do not create additional confirmatory tests.
