# Study 4 statistical analysis plan — candidate

This plan reuses Study 3's statistical procedures without changing them. It is frozen prospectively as Study 4 protocol v1.0.0; no forecasts or outcomes have been analyzed under it.

## Outcomes and paired samples

For each retained fixture, log loss is `-ln(p_observed)` for home/draw/away outcome. RPS is the mean of squared errors in cumulative probabilities at home and home-or-draw. Gain is baseline loss minus candidate loss, so positive values favor the candidate. A compares Poisson with unweighted Dixon–Coles; B compares unweighted with selected weighted Dixon–Coles. Use each comparison's paired successful fixture IDs; separately recompute both metrics on the intersection where all three models succeeded. Never subtract losses on different IDs. Zero observed probability yields infinite log loss and is retained; invalid forecasts remain unavailable.

Report eligible counts, successful predictions, pair counts, coverage, both model losses, gains, relative loss reduction where defined, and positive/negative/zero paired differences by competition and period. Report validation grid coverage and test coverage separately. No retries, fallback, clipping or imputation.

## Pooled inference

Primary estimand: match-weighted mean paired gain. Robustness estimand: equal-weight mean of competition gains. Resample occupied Monday–Sunday blocks independently within each competition, drawing its observed number of blocks and carrying paired scores/counts together. Use 10,000 draws, linear percentile pointwise 95% intervals, and the Study 3 centered two-sided plus-one procedure. Use identical draws across metrics and comparisons as required by the implementation. Flag competition periods with fewer than ten occupied blocks. The candidate cohort has eight non-randomly selected competitions; generalization is limited to this cohort.

For descriptive competition-level associations, use Pearson as primary and average-rank Spearman as secondary, with descriptive OLS slope/intercept/R². Use 10,000 whole competition-pair bootstrap draws for pair intervals and the Study 3 conditional weekly block bootstrap with features fixed. Permute whole gains across fixed features, exact through eight units and 100,000 plus-one random permutations above eight. Treat all these associations as exploratory due to n=8; report undefined/degenerate results and reasons, and do not claim independent validation from them.

Use two-sided alpha .05 and Study 3's Holm families for A/B performance comparisons (match-weighted and equal-competition, log loss and RPS) and exploratory association families. Keep planned family sizes when a result is undefined as in Study 3. Sensitivity analyses do not create new confirmatory families.

## Feature harmonization

Build only with development plus validation rows, matching Study 3 definitions and names where meaningful. At minimum preserve the Study 3 low-scoreline, mean total goals and home/away/competition profile definitions. Do not substitute superficially similar Task 22 profile definitions without an explicit crosswalk. Freeze the feature table before opening test forecasts. With eight competitions, describe feature ranges and estimates; correlations remain exploratory.

## Sensitivity set

1. Exclude each four-cycle competition (NWSL, Brazil, Australia) jointly, then separately; report the resulting cohort and match counts.
2. Exclude A-League Women for its 232-fixture total and 54-fixture validation set.
3. Leave one competition out in turn.
4. Compare pairwise and three-model common samples.
5. Report model and pair coverage, failure reasons, and available/missing fixture characteristics without recovering missing forecasts.
6. Recalculate temporal bootstrap inference using 1-, 2- and 4-week blocks while retaining the one-week primary convention.
7. Assess flagged competition contexts, especially team-count/format transitions, Norway's split phase, Brazil's COVID interruption, and WSL's awarded result, with explicit retained samples. Any sensitivity requiring refitting must be specified before Task 25 and use the same validation-only selection rules.

Do not repeat Study 3's irrelevant jurisdiction/region, venue, hub, or cross-league calendar sensitivities where the women's data do not support them.
