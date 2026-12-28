# Study 5 statistical analysis plan — draft v0.2

**Status:** review draft; not frozen; no model fitting or inferential analysis performed.

## Estimands and aggregation

For each registered contrast and metric, define fixture-level paired differences on the relevant successful common fixture set. Log Loss difference is candidate minus comparator (negative favors candidate); RPS follows the same sign. The primary summary is the mean within-competition contrast followed by an equal-weight mean across the eligible fixed competition set. Report match-weighted pooled estimates as complementary. Also report per-season summaries and distributions across competition-folds; do not treat folds as independent replications. Preserve each pair's own successful common sample, the all-configuration successful intersection, full-denominator coverage for every strategy, and the full-window-available sensitivity.

## Registered confirmatory contrast groups

| Research question | Contrast family | Primary metric | Multiplicity family |
|---|---|---|---|
| Historical depth | Each of six fixed uniform windows vs uniform expanding | Log Loss | 6 tests per gender stratum; Holm separately by metric and gender |
| Temporal weighting | Validation-selected exponential, linear, and season-geometric vs uniform expanding | Log Loss | 3 tests per gender stratum; Holm separately by metric and gender |
| Stability / reselection | Rolling vs fixed for best uniform, exponential, linear, season-geometric, and best overall strategy | Log Loss | 5 tests per gender stratum; Holm separately by metric and gender |

RPS is secondary and has its own Holm family for each research question and gender stratum. The explicit test register is in `hypothesis_multiplicity_matrix.csv`. Selected strategies are evaluated only under validation selection and are not test-selected winners. The best-overall strategy is registered for rolling-vs-fixed stability; its contrast against uniform expanding is an exploratory/additional contrast unless researchers approve an explicit multiplicity family before OOS access.

Complementary analyses retain all 21 pairwise comparisons among the seven historical-depth configurations and all 13 individual nonuniform expanding-support configurations versus uniform expanding. Do not add these to or conflate them with the primary families; define their Holm families by research question, metric and gender stratum, with separate family IDs. Report adjusted p-values and unadjusted estimates/intervals. Any test-selected “winner” is descriptive only.

## Pairing, uncertainty and dependence

Primary inference uses paired temporal block bootstrap with a fixed set of eligible competitions in each gender stratum. Build calendar blocks within competition on a shared continuous weekly calendar anchored at Monday 1970-01-05. Primary blocks are 28 days; sensitivity blocks are 7 and 14 days. Include empty calendar intervals between observed fixtures in the block index so off-season weeks remain part of the temporal span; do not compact observed-match weeks. Blocks may cross season and fold boundaries. Within each bootstrap replicate, sample the competition's calendar blocks with replacement, taking as many blocks as the competition's calendar span contains, and include all paired fixture differences whose date falls in sampled blocks, preserving multiplicity. Compute each competition's resampled mean, then equally average competitions. Match-weighted pooled contrasts are reported separately.

Use 10,000 replicates, NumPy `Generator(PCG64)` and deterministic `SeedSequence` streams derived from base seed `20261230` plus contrast-family, metric, gender and block-length codes. Do not redraw invalid replicates: record a replicate invalid if any fixed competition has no paired fixture after resampling. Report invalid replicate counts and do not produce an interval if more than 5% are invalid; this cutoff is a proposed approval item. Use two-sided percentile 95% intervals. For the bootstrap p-value, center replicate estimates at the observed estimate, `p = (1 + sum_b I(|theta*_b - theta_hat| >= |theta_hat|))/(B_valid + 1)`; Holm adjusts registered p-values. Hierarchical competition-resampling (sample competitions with replacement, then temporal blocks within each sampled competition) is a sensitivity for between-competition uncertainty, not the primary inference. It uses a separate seed root (`20261231`) and the same replicate count.

Repeated fixtures across configurations are paired by canonical fixture key. Shared histories create residual dependence across adjacent folds even with temporal blocks. State this limitation; do not claim independent-fold standard errors. Fixed-competition bootstrap inference supports temporal uncertainty conditional on this observed competition set; hierarchical resampling explores competition variation.

## Coverage and robustness reporting

For every contrast and gender, report: candidate denominator, each side's successful forecast count/coverage, pairwise successful fixture intersection, equal-competition and match-weighted performance, and all-configuration intersection. Report prediction coverage and convergence on the full candidate denominator as operational outcomes, not as performance on the successful subset. Repeat key estimates for full-window-available fixtures and with flagged-cycle training rows excluded. Keep valid scored rows from flagged cycles in the primary histories. Cycle classifications must separate genuinely incomplete from completeness unverified.

## Explanatory analyses

Use the covariates and transformations fixed in protocol v0.2. Calculate weighted ESS as `(sum w)^2 / sum(w^2)` from positive training weights at competition level and separately for each prediction team, where a match contributes its positive weight to each participating team. Also report nominal count, positive-weight count, realized span and cold-start indicators. No causal interpretation; ESS is not an effective number of independent observations. Relate covariates to paired performance differences with descriptive plots and competition/season summaries; any regression is exploratory and must account for repeated competition-fold observations (cluster at competition and disclose the small competition count). Do not interpret gender-stratum differences causally.

## Pre-fit operations and workload

Preflight reports 38 competitions and 144 candidate OOS folds; model convergence may reduce usable performance samples but not denominators. Twenty candidates are evaluated at every prediction date. Validation selection initially evaluates the same 20 candidates; its eligible candidate intersections are strategy-specific. Fixed selection consumes the initial validation cycle. Rolling reselection consumes the preceding completed validation cycle at each OOS origin. Stored candidate predictions avoid all selection-specific refits; only genuinely unique positive-history/weight fingerprints require a fit. The workload table reports requests and unique fingerprints without assuming optimizer success or runtime. Benchmarking is proposed but not executed.
