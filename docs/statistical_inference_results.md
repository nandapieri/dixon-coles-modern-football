# Statistical Inference and Model Comparison

## Scope and provenance

This analysis uses only existing frozen 2025/26 test predictions. No models were
refitted, parameters tuned, probabilities regenerated, missing values imputed,
or source datasets modified. The multi-league test file and Task 06 E0 file are
both required. Their E0 observations are checked for exact agreement and included
once, not concatenated twice. Schemas, unique match/model keys, outcomes, fixture
coverage and the final validation-selected configurations are verified against
the saved manifests and tables. Frozen daily decays are E0=0.005, SP1=0.0018,
D1=0.0009, I1=0.0009, F1=0.0018.

The 2025/26 season was excluded from parameter selection, but its results have
already been inspected in Tasks 05–07. It is therefore **not newly untouched or
an independent confirmatory test** for this inference stage. The specified pooled
comparisons are primary within this task; this label does not remove that history.

## Statistical methodology

A compares independent Poisson (baseline) with unweighted Dixon-Coles (candidate).
B compares unweighted Dixon-Coles (baseline) with weighted Dixon-Coles (candidate).
For each metric, difference = baseline loss − candidate loss; positive means the
candidate has lower loss. Natural-log multiclass log loss and RPS preserve the
existing definitions. RPS uses H → D → A and averages the two squared cumulative
probability differences with factor 1/2. No clipping or manual adjustment is used.
Nonfinite loss differences would stop inference, not trigger selective deletion.

Fixtures are joined by league and match identifier, with date/outcome agreement
checks. Each comparison uses its own pairwise valid cases, not the stricter
three-model intersection used in Task 07. Consequently A and B need not have the
same sample size and their estimates concern their respective available cases.
No sample is selected using loss magnitude or observed performance.

The paired block bootstrap uses **5,000 replications**,
base seed **20261113**, and deterministic comparison/scope seed offsets recorded in
the CSVs. Blocks are occupied calendar weeks, Monday through Sunday, identified
by full Monday date including year. Empty weeks contain no eligible pairs and
are not sampled. Every sampled week retains all its paired match differences.
Each league draws its original number of occupied weeks with replacement.
Block sums/counts give exactly the same match-weighted mean as copying all
paired observations in the sampled blocks. Match counts can vary per replicate
because week sizes differ. Log loss and RPS use the same draws within a comparison
and scope (same seed), preserving their common pairwise sample.

95% intervals are the 2.5th/97.5th percentiles of the **uncentered** bootstrap mean
distribution, using NumPy's linear quantile interpolation. P-values instead impose
the null of zero mean: subtract the observed mean from **every original paired
difference**, then apply the same block draws. Equivalently, null replicate =
bootstrap mean − observed mean. The two-sided p-value is
`(1 + count(abs(null replicate) >= abs(observed mean))) / (B + 1)`.
A floating-point tie tolerance of 1e-14 × max(1, abs(observed mean)) is used.
This is not an uncentered-bootstrap zero-crossing calculation. The +1 correction
avoids reporting a zero Monte Carlo p-value.

For the five-league pool, each eligible match has equal observed weight:
sum of all paired differences / total paired matches. This is **not an equal-league
average**. Blocks are resampled independently within league, keeping each league's
original number of blocks; pooled replicates use all sampled matches in one
numerator/denominator. Null centering subtracts the global match-weighted mean
from every match, retaining relative league heterogeneity rather than imposing
five separate zero-mean nulls. League weights may vary across replicates as block
sizes vary; the observed estimate is always match-weighted.

## Coverage and missing predictions

| comparison | league | baseline | candidate | total_eligible_fixtures | paired_matches | excluded_matches | coverage_pct | baseline_missing_or_invalid | candidate_missing_or_invalid | both_missing_or_invalid |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | D1 | poisson | dixon_coles | 306 | 274 | 32 | 89.54 | 1 | 32 | 1 |
| A | E0 | poisson | dixon_coles | 380 | 375 | 5 | 98.68 | 1 | 5 | 1 |
| A | F1 | poisson | dixon_coles | 306 | 305 | 1 | 99.67 | 1 | 1 | 1 |
| A | I1 | poisson | dixon_coles | 380 | 377 | 3 | 99.21 | 1 | 3 | 1 |
| A | SP1 | poisson | dixon_coles | 380 | 379 | 1 | 99.74 | 1 | 1 | 1 |
| B | D1 | dixon_coles | dixon_coles_weighted | 306 | 249 | 57 | 81.37 | 32 | 26 | 1 |
| B | E0 | dixon_coles | dixon_coles_weighted | 380 | 375 | 5 | 98.68 | 5 | 1 | 1 |
| B | F1 | dixon_coles | dixon_coles_weighted | 306 | 305 | 1 | 99.67 | 1 | 1 | 1 |
| B | I1 | dixon_coles | dixon_coles_weighted | 380 | 377 | 3 | 99.21 | 3 | 1 | 1 |
| B | SP1 | dixon_coles | dixon_coles_weighted | 380 | 379 | 1 | 99.74 | 1 | 1 | 1 |

`total_eligible_fixtures` counts all expected test fixtures. Paired availability
requires both model statuses to be successful and both probability vectors to
be valid. The baseline/candidate missing counts can overlap; the combined
exclusion count is their union. No failed prediction is substituted.

Convergence failures in D1 are a material source of selection bias. Pairwise
complete-case inference is conditional on the retained cases and does not recover
full-season performance or missing-at-random behavior. Unknown promoted-team
predictions and any invalid vectors are likewise unavailable. Coverage is reported
separately for each comparison rather than concealed by a single pooled count.

## Per-league exploratory comparisons

| league | comparison | metric | n_paired | n_week_blocks | mean_loss_difference | ci_lower | ci_upper | ci_includes_zero | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E0 | A | log_loss | 375 | 36 | 0.001908 | -0.000131 | 0.00524 | True | 0.15237 |
| E0 | A | rps | 375 | 36 | 8e-05 | -2.2e-05 | 0.000207 | True | 0.161968 |
| SP1 | A | log_loss | 379 | 37 | 0.001019 | -0.001527 | 0.004436 | True | 0.515497 |
| SP1 | A | rps | 379 | 37 | 1.2e-05 | -0.000139 | 0.000156 | True | 0.869626 |
| D1 | A | log_loss | 274 | 33 | 0.005506 | -0.002339 | 0.013359 | True | 0.166167 |
| D1 | A | rps | 274 | 33 | 0.000346 | -0.000444 | 0.001121 | True | 0.378124 |
| I1 | A | log_loss | 377 | 36 | 0.000559 | -0.003326 | 0.00447 | True | 0.779444 |
| I1 | A | rps | 377 | 36 | 4.8e-05 | -0.000322 | 0.000417 | True | 0.802839 |
| F1 | A | log_loss | 305 | 33 | 0.000611 | -0.002353 | 0.003563 | True | 0.680664 |
| F1 | A | rps | 305 | 33 | 1.6e-05 | -0.000271 | 0.000295 | True | 0.902619 |
| E0 | B | log_loss | 375 | 36 | -0.001869 | -0.020407 | 0.016087 | True | 0.84943 |
| E0 | B | rps | 375 | 36 | 0.000722 | -0.004342 | 0.005712 | True | 0.785043 |
| SP1 | B | log_loss | 379 | 37 | 0.003213 | -0.007322 | 0.014376 | True | 0.554289 |
| SP1 | B | rps | 379 | 37 | 0.000646 | -0.00293 | 0.004462 | True | 0.727255 |
| D1 | B | log_loss | 249 | 33 | -0.000128 | -0.007202 | 0.007136 | True | 0.973405 |
| D1 | B | rps | 249 | 33 | 0.000282 | -0.002064 | 0.002596 | True | 0.816237 |
| I1 | B | log_loss | 377 | 36 | 0.000223 | -0.006431 | 0.006918 | True | 0.95181 |
| I1 | B | rps | 377 | 36 | 0.000345 | -0.001796 | 0.002448 | True | 0.753249 |
| F1 | B | log_loss | 305 | 33 | -0.001619 | -0.014572 | 0.011558 | True | 0.805439 |
| F1 | B | rps | 305 | 33 | -0.000477 | -0.004504 | 0.003679 | True | 0.823035 |

These p-values are **exploratory and unadjusted**. Confidence intervals explicitly
report whether zero is included. A positive mean alone is not sufficient evidence
of improvement, and no strong confirmatory league-specific claim is made from
these twenty unadjusted tests.

## Match-weighted pooled comparisons and multiplicity

| comparison | metric | n_paired | n_week_blocks | mean_loss_difference | ci_lower | ci_upper | ci_includes_zero | p_value | p_value_holm | holm_reject_0_05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | log_loss | 1710 | 175 | 0.001759 | -6.8e-05 | 0.00364 | True | 0.065787 | 0.131574 | False |
| A | rps | 1710 | 175 | 8.9e-05 | -7.7e-05 | 0.000255 | True | 0.276145 | 0.55229 | False |
| B | log_loss | 1685 | 175 | 4.5e-05 | -0.005585 | 0.00579 | True | 0.986203 | 0.986203 | False |
| B | rps | 1685 | 175 | 0.000339 | -0.001301 | 0.002061 | True | 0.706859 | 0.706859 | False |

Holm step-down Bonferroni adjusts the two primary pooled comparisons (A and B)
**separately for each metric**: two families of size two, not one family of four.
Both raw and adjusted p-values are reported. Intervals remain pointwise 95%
percentile intervals, not Holm-adjusted simultaneous intervals; CI inclusion and
adjusted test decisions need not coincide. The two metrics are not additionally
corrected across families, and the tests are approximate bootstrap tests.

- A, log_loss: no rejection after the specified Holm adjustment at 0.05; this is not evidence of equivalence.
- A, rps: no rejection after the specified Holm adjustment at 0.05; this is not evidence of equivalence.
- B, log_loss: no rejection after the specified Holm adjustment at 0.05; this is not evidence of equivalence.
- B, rps: no rejection after the specified Holm adjustment at 0.05; this is not evidence of equivalence.

## Interpretation and limitations

Inference refers to fixed, previously estimated, validation-selected forecasts,
conditional on this one test season and observed prediction availability. Bootstrap
replicates do not repeat training or validation selection, so uncertainty from
those stages is not fully propagated. No causal claim or general model-superiority
claim follows. Failure to reject zero does not prove equivalence or absence of
practically relevant differences.

Calendar-week resampling is an approximation. It treats occupied week blocks as
exchangeable within league, ignores dependence spanning week boundaries, and does
not fully model shared teams, changing seasonal conditions, expanding-window
refitting, international scheduling, or cross-league shocks. Independent bootstrap
draws by league do not assert that real leagues are independent in every respect;
remaining cross-league dependence can make pooled uncertainty inaccurate. Unequal
week sizes, finite numbers of occupied blocks, Monte Carlo error and the percentile
method's finite-sample limitations also constrain precision. No alternative block
lengths or further inference searches were introduced.

The figures show per-league exploratory and pooled pointwise confidence intervals,
with a vertical zero reference. Orange points are match-weighted pooled estimates.
A confidence interval or p-value must be read with coverage, multiplicity and
historical-test-reuse limitations, not as proof of universal predictive advantage.

## Reproduction and references

Run `notebooks/05_statistical_inference.ipynb` with `.venv`; run
`python -m pytest` for all automated tests. The reusable module is
`src/dixon_coles_modern/inference.py`. Missing required prediction artifacts cause
a hard error; no reconstruction is attempted. Input hashes are verified before
and after execution and stored in local Git-ignored
`data/processed/inference_manifest.json`. No match-level differences are exported.
The three output CSVs, report and two figures contain aggregate inference only.

- [SciPy: percentile bootstrap interval definition](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html).
- [Hesterberg: bootstrap hypothesis testing and null centering](https://pmc.ncbi.nlm.nih.gov/articles/PMC4784504/).
- [Holm step-down correction reference implementation](https://www.statsmodels.org/stable/_modules/statsmodels/stats/multitest.html).

The implementation uses existing NumPy/pandas/Matplotlib dependencies only; these
references do not introduce statsmodels or a new project dependency. Manuscript
writing and further modelling remain outside this task.
