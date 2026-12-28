# Study 5 research protocol — draft for review

**Title:** How Much Historical Data Is Still Useful for Football Prediction?
**Status:** Draft v0.1. Not frozen; no experiments have been run.
**Scope:** Existing 30 men's and 8 women's competition result archives; no additional result/player data acquisition. Squad continuity is deferred to future research because Tasks 29/29B found insufficient verified longitudinal player coverage and unresolved data-use rights.

## 1. Purpose and questions

Study 5 will quantify how the depth and temporal weighting of result history relate to Dixon-Coles predictive performance, operational coverage and cross-season stability. It will retain the maximum feasible share of the 38 existing competitions, with men's and women's samples reported separately.

1. How does historical training depth affect predictive performance and coverage?
2. Which temporal weighting strategies provide the greatest predictive benefit?
3. How stable are selected configurations across evaluation seasons?
4. Does historical information density help explain differences in window performance?
5. How do findings vary across competitions and the separate men's and women's samples?

Squad continuity remains a future hypothesis: a more stable squad may reduce the need for long match-result histories or change the benefit of temporal weighting. It is not a Study 5 covariate or adjustment.

## 2. Data and chronological design

Use the existing Study 1–4 scored regular-season candidate fixtures and canonical competition/team identifiers. Preserve source fixture keys, source status basis, cycle labels and known format/source flags. Do not fetch additional match results. Use the Task 28 availability ledger to assign cycle status. The ledger contains 180 men's and 41 women's represented cycles; one women's WSL cycle is incomplete/unverified. A “complete” ledger label is not independent official-calendar verification for every source. Primary fold roles use complete cycles only, but the draft retains scored rows from flagged cycles as historical training information and asks for an exclusion sensitivity (decision D6).

Within each competition, order complete cycles by first fixture date. Draft rolling-origin sequence:

- Earliest complete cycle: warm-up history, never scored as an evaluation fold.
- Second complete cycle: validation for choosing the Experiment B weighting configuration.
- Every subsequent complete cycle: sequential out-of-sample fold.

A competition with fewer than three complete cycles has no fold under this proposed sequence; the current availability ledger gives 30 men's and 8 women's competitions at least three. In a fold, predict every fixture in date order. All fixtures on a date are forecast before any result from that date is added. Every fit uses only dates strictly earlier than the prediction date, in line with existing Study 5 audits and Study 3/4 utilities. No same-day training rows enter.

The fixed rolling windows are exact calendar intervals `[d − H, d)`, using calendar-month subtraction for H = 3, 6, 12, 18, 24 or 36 months. Expanding history is all retained scored rows with date `< d`. At season starts a short window can be empty; retain forecast rows with `fit_failed: empty history` and report this as coverage loss. If a team has no training appearance, still attempt the configured forecast where the implementation permits and retain any prediction failure. Do not silently drop cold-start fixtures or make an arbitrary team-match cutoff.

## 3. Experiments

### Experiment A — historical depth

Fit the existing Dixon-Coles model with uniform weights under each of seven histories: 3, 6, 12, 18, 24, 36 calendar months, and expanding. Everything else (score grid, optimizer, training-date rule, output schema and team identities) stays fixed. The primary depth contrasts are all pairwise comparisons among the seven configurations; preserve each pair’s own common fixture intersection.

### Experiment B — temporal weighting

To isolate weighting from history depth and reduce the grid, compare the weighting families on the same expanding-history support. The shared baseline is uniform expanding history. Compare it with exponential, linear age taper and season-geometric candidates in the [configuration matrix](../results/tables/study5_research_protocol/experimental_configuration_matrix.csv). A full depth-by-weighting factorial is not primary; it is an optional expansion requiring approval (D3).

For fixture date d, match i, age `a_i(d) = (d − date_i)` in days, and all prior eligible matches `date_i < d`:

- **Uniform within a window:** `w_i(d) = 1` for `d − H ≤ date_i < d`, zero otherwise. For expanding, use all prior dates with weight 1.
- **Exponential:** `w_i(d) = exp(−xi × a_i(d))`, on the shared expanding support. Initial grid: xi ∈ {0, 0.0009, 0.0018, 0.0036, 0.005, 0.007} per day. xi = 0 is the shared uniform baseline, so five nonuniform values are listed separately in the matrix. This reuses the refined Study 3/4 decay grid. Approximate half-lives for positive xi are 770, 385, 193, 139 and 99 days.
- **Linear age taper:** `w_i(d) = 1 − eta × a_i(d)/L(d)`, where `L(d) = 1 + max_j a_j(d)` days across expanding history. Grid eta ∈ {0.25, 0.50, 0.75, 1.00}; eta = 0 would duplicate uniform. Weights remain nonnegative and recent matches receive weight 1.
- **Season-geometric:** `w_i(d) = gamma ^ k_i(d)`, where `k_i(d)` is the nonnegative number of audited competition-cycle steps between match i’s cycle and the prediction fixture’s cycle. Grid gamma ∈ {0.25, 0.50, 0.75, 0.90}; gamma = 1 duplicates uniform. Cycle order and season assignment must be reviewed where calendar boundaries or format changes are flagged. The cycle index must preserve known skipped years; if a gap cannot be resolved from existing cycle labels, do not calculate this family for that competition until the mapping is reviewed.

All candidate weights have maximum 1 and are passed to the existing Dixon-Coles weighting path. Do not normalize weights differently by family. The shared uniform expanding baseline appears once in the unique workload count.

### Experiment C — cross-season stability

Report each complete out-of-sample cycle separately and in chronological order. Two deployment questions are distinct:

1. **Fixed configuration (primary):** Experiment A has no parameter selection. For Experiment B, select a single family/parameter per competition using only the second complete cycle’s validation Log Loss, then freeze it over all later OOS cycles. If parameters tie at unrounded validation Log Loss, choose the less concentrated option: uniform first, then larger xi half-life / smaller linear eta / larger season gamma; exact tie ordering requires approval.
2. **Rolling reselection (secondary):** before each OOS cycle, reselect the weighting family/parameter using only the immediately preceding completed cycle; evaluate the next cycle. Each forecast remains strictly chronological. Report selected family/parameter frequencies, changes between successive folds and per-season performance. Outcomes from an earlier OOS fold may therefore become validation data for a later fold, so folds are dependent and this estimates an adaptive updating pipeline, not repeated untouched holdouts.

Pre-fit fold and fixture counts are in the eligibility matrices. A candidate OOS fold is a complete cycle after warm-up and validation. A fixture is labelled as having nonempty training history if at least one result lies in its configured history interval; this is a data-availability indicator, not a model-eligibility guarantee. Team cold-start slots, fit failures and convergence are retained as operational outcomes. No model fits or convergence claims are included in these counts.

## 4. Model and forecasts

Reuse the existing penaltyblog Dixon-Coles implementation and Study 3/4 conventions after a version check: same parameterization, optimizer and options (`maxiter=1000`, `ftol=1e−8`, gradient fitting), no retries/fallbacks, and score grid 0–19 with the existing normalization. Estimate model parameters separately at each competition, prediction date and configuration. Feed only regulation-time candidate goals according to the existing source preparation rules. Forecast outcomes are ordered home win/draw/away win (H/D/A).

Retain one expected forecast row per fixture/configuration, including fit failures, prediction failures, error text, training count/date span/fingerprint and raw score-grid mass. Never impute probabilities, clip invalid probabilities, retry a failed fit or delete a failed fixture from coverage denominators. Convergence and prediction validation follow the existing evaluation utilities.

## 5. Sample and current pre-fit screen

Under the proposed first-complete warm-up + second-complete validation rule, current archives yield 120 men's and 24 women's complete OOS season folds, comprising 36,864 men's and 3,560 women's fixture rows before convergence. The fixture-window audit indicates nonempty competition history for 99.593% of men's and 98.483% of women's 3-month OOS fixtures. At 6 months the rates are 99.989% and 99.775%; at 12 months and longer they are 100% in this audit. These figures do not guarantee that all teams have earlier observations or that an optimizer converges. For 3 months, the first test fixture date has empty competition history in 50/120 men's and 21/24 women's folds, exposing off-season effects despite high within-season fixture coverage.

Training histories in that screen include all retained scored candidate rows; incomplete-cycle exclusions have not been recalculated. Use these numbers as a pre-fit baseline, not a frozen eligible cohort. The [cycle-role matrix](../results/tables/study5_research_protocol/competition_cycle_role_matrix.csv), [fold matrix](../results/tables/study5_research_protocol/competition_fold_eligibility.csv) and [window summary](../results/tables/study5_research_protocol/window_fold_coverage_summary.csv) expose the draft counts. The [workload table](../results/tables/study5_research_protocol/computational_workload_estimate.csv) estimates 242,125 unique nonempty-history configuration/date fits and 737,280 forecast rows for men, plus 26,674 fits and 71,200 rows for women; these counts exclude validation-selection refits and do not estimate wall-clock time. Regenerate the pre-fit matrices with [`study5_protocol_preflight.py`](../scripts/study5_protocol_preflight.py).

## 6. Explanatory analysis

Exploratory competition-season associations may relate paired performance gains to:

- log mean and median prior match appearances per team at prediction dates;
- weighted effective sample size `ESS = (Σw_i)^2 / Σ(w_i^2)`, training-match count and share of teams with prior observations;
- elapsed days since the competition’s last earlier fixture, long gaps, empty calendar months and off-season indicators;
- team-slot cold-start rate and fixture prediction coverage;
- pre-evaluation scoring characteristics (mean goals, draw rate, low-score share, home/away scoring balance) computed only from pre-fold history;
- season-to-season changes in pre-fold scoring rates/scoreline distribution and documented competition-format changes.

Use covariates available before each prediction date or fold. Do not construct explanatory features from the OOS season’s results. Treat correlations/regressions as exploratory, report points and uncertainty, and avoid causal or gender-population interpretations. Show men/women separately; the women’s 8-competition panel has low competition-level power.

## 7. Data integrity, exclusions and sensitivities

Before any fit, confirm unique fixture keys, nonnegative regulation scores, no same-team fixtures, competition/cycle labels, source provenance and team identity mappings. Keep domestic regular-season candidate filters from Studies 3/4. Flag competition format changes, partial or independently unverified seasons, nonstandard stages, promotions/relegations and long source gaps. Preserve the observed data rather than silently making a season complete.

Proposed sensitivities: (i) remove incomplete/unverified cycles from training histories as well as fold roles; (ii) remove flagged format-change seasons; (iii) exclude competitions with only four complete cycles; (iv) pairwise versus all-configuration intersections; (v) low-score grid-tail mass and failed/converged fit coverage; (vi) fixed versus rolling reselection; (vii) alternative temporal block lengths. Any changes to the existing parser, model implementation, score grid or source eligibility require an amended draft before fitting.

## 8. Open decisions

Researcher approval is requested on the eight proposals in [researcher_decisions_for_approval.csv](../results/tables/study5_research_protocol/researcher_decisions_for_approval.csv), especially the fold split, the expanding-support weighting comparison, whether flagged incomplete rows remain trainable, and inference families/block lengths. This document is ready for review only. It is not a frozen protocol, and no experiment has been executed.
