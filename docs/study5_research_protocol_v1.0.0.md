# Study 5 research protocol v1.0.0

**Freeze state:** frozen v1.0.0 at 2026-12-28T21:08:50Z after all registered pre-freeze integrity checks passed. **No Study 5 validation or OOS experiment is included in this freeze.**

## Research purpose and boundary

Study 5 estimates how historical match-result depth and temporal weighting affect Dixon–Coles prediction, coverage and cross-season stability. Retain all 38 candidate competitions (30 men's and 8 women's) and all 144 candidate OOS folds (120 men's, 24 women's). Use only the match-result archives and competition identities already in the repository. Do not acquire results or player data. Defer squad-continuity analysis. The untested future hypothesis is that greater squad continuity can preserve the relevance of older results and reduce the need for aggressive temporal decay.

Several candidate seasons and competitions were examined in Studies 1–4. This chronological design is not an entirely independent research replication. See the frozen cycle-level prior-exposure inventory and manifest. The Task 28 ledger's `complete` label means complete in that ledger; it does not assert independent official schedule verification. The one identified genuinely incomplete scored cycle is WSL 2020/21, which contains valid played-score rows and a separately documented awarded fixture without a played regulation score. Keep those valid rows in primary histories and exclude all rows from flagged cycles in the registered sensitivity. Do not relabel cycles with unverified schedules as genuinely incomplete.

## Chronological cohort

Within each competition, the first observed ledger-complete cycle is warm-up, the next is the initial validation cycle, and all later observed ledger-complete cycles are OOS folds. The full candidate set remains in every denominator. On every prediction date, training rows must satisfy `match_date < prediction_date`; all same-day matches are excluded before any weighting. All fixtures on a prediction date are forecast before any results from that date could enter training.

Keep early OOS dates even when the archive does not cover the full nominal history window. Record nominal window, available input rows, positive-weight rows, realized oldest/newest positive ages, realized history span, finite-window availability, team support, team and competition ESS, and training-input fingerprint. The primary uses each available archive as observed. The full-window sensitivity retains only dates where each finite-window side of the contrast has its entire calendar window available; expanding-support configurations have no finite cutoff and are not restricted by this sensitivity. Keep pairwise comparison denominators separate from full-denominator coverage.

## Models, weights and 20 unique configurations

Fit the installed `penaltyblog.models.DixonColesGoalModel` independently by competition, prediction date and unique weighted history. Pin penaltyblog 1.13.1, the repository's existing Study 3/4 fit conventions (`maxiter=1000`, `ftol=1e-8`, analytical gradient), and the existing regulation-time result preparation. Forecast output uses the existing 0–19 goals per side score grid, its existing finite-grid normalization, and H/D/A outcome order. Do not retry or replace failed fits or forecasts. Record a row and reason for every candidate fixture/configuration, including empty support, optimizer non-convergence, unavailable teams or invalid probability output.

| Family | Configurations | History input and weights |
|---|---:|---|
| Uniform historical depth | 3, 6, 12, 18, 24, 36 calendar months; expanding | `w=1` for `d-H <= match_date < d`; expanding retains all prior scored rows |
| Exponential | `xi` = 0.0009, 0.0018, 0.0036, 0.005, 0.007 per day | Expanding input, `w=exp(-xi*a)` |
| Linear finite horizon | `T` = 180, 365, 730, 1460 days | Expanding input, `w(a;T)=max(0,1-a/T)` |
| Season-geometric | `gamma` = 0.25, 0.5, 0.75, 0.9 per cycle | Expanding input, `w=gamma^k`, where `k` is the integer difference between the target and training cycle's leading calendar year |

Age `a` is integer elapsed days from match date to prediction date. A linear row has positive support iff `a<T`; its effective training support is finite despite the expanding input archive. Before computing a training team set, ESS, input fingerprint or model object, filter every row with weight `w<=0`. The library constructor includes every team represented in the rows supplied to it, even where an input weight is zero. Therefore the production adapter must pass only positive-weight rows. Teams absent from positive support remain cold starts and can fail prediction; do not impose an arbitrary training-match eligibility threshold.

The 20-configuration matrix is frozen at [v1.0.0 configuration matrix](../results/tables/study5_research_protocol/v1.0.0/experimental_configuration_matrix.csv). Cache equivalence requires identical ordered positive match payloads, identical exact little-endian float64 weights, and identical frozen fit specification. The base weighted-history fingerprint is domain-separated SHA-256 over positive match payloads and exact weights; the fit-cache key adds a SHA-256 of model class, penaltyblog version, optimizer settings, gradient setting, and adapter source hash. Preserve separate config/fixture output rows when a fit is reused.

## Validation selection

The five selectors are competition-specific and operate only on the relevant validation-cycle predictions:

1. Best uniform history among all seven uniform configurations.
2. Best positive exponential parameter among five positive `xi` values.
3. Best linear horizon among four `T` values.
4. Best season-geometric parameter among four `gamma` values.
5. Best overall among the 14 expanding-support configurations: uniform expanding and all 13 nonuniform configurations. The six short fixed uniform windows do not enter overall temporal-weighting selection.

For a selector, use the successful validation fixture intersection across every candidate in that selector's set. The candidate denominator is every scored candidate fixture in that competition's validation cycle. Primary selection is adequate only with at least 40 successful common fixtures and at least 80% of that denominator. Also run a preregistered selection sensitivity requiring at least 100 successful common fixtures and the same 80% fraction. The 100-fixture analysis is a selection/robustness sensitivity, not an additional confirmatory family; report availability, selected configurations, estimates and coverage separately without using it to replace primary H-family decisions. When a selector is inadequate under a rule, it is unavailable under that rule: do not fall back, expand its comparison set, use the OOS cycle, or delete failures from coverage. Selection intersections are specific to their candidate set, so short-window failures cannot affect any weighting-family selector.

Compute Log Loss in canonical fixture-key order with unrounded values. The tie set contains candidates whose mean validation Log Loss is within `1e-12` of the minimum. Within-family ties prefer, in order: longer uniform window (expanding longest), smaller exponential `xi`, larger linear `T`, or larger season `gamma`. For the overall selector, first prefer uniform expanding if in the tie set; otherwise prefer the candidate with the largest arithmetic mean of competition-level validation ESS across the identical successful validation fixture keys; then choose lexical `configuration_id` ascending. Fixed selection uses the initial validation cycle and remains fixed across all OOS folds. Rolling reselection uses the immediately preceding completed cycle's candidate predictions as validation at each OOS origin. If that preceding selector is unavailable, no configuration is selected for that origin; never use current OOS results.

## Registered hypotheses and metrics

For every loss contrast use **reference loss minus candidate loss**; positive values favor the candidate.

- **H1, historical depth:** six fixed uniform windows versus uniform expanding, plus validation-selected best uniform versus uniform expanding. Seven contrasts per metric/gender family.
- **H2, temporal weighting:** validation-selected best exponential, linear, season-geometric and overall strategy versus uniform expanding. Four contrasts per metric/gender family.
- **H3, cross-season stability:** rolling reselection versus fixed initial selection for each of the five selectors. Five contrasts per metric/gender family.

Log Loss is primary; RPS is secondary. Apply separate Holm families by H1/H2/H3, metric and gender stratum. A selected strategy is confirmatory only under validation selection and its registered H-family. Do not claim a test-selected winner. Complementary families retain all 21 pairwise contrasts among the seven fixed uniform histories and all 13 individual nonuniform configurations versus uniform expanding, each corrected separately by research question, metric and gender. The six fixed-window-versus-expanding tests appear in H1 and again in the all-pairs complementary family; the complementary family does not replace H1's adjustment.

Pair forecasts by canonical fixture key. A pair's performance sample is the intersection of valid forecasts for its reference and candidate. An all-configuration sample requires valid forecasts from all compared configurations. Report each side's full-denominator coverage and convergence separately. Never let the shortest history define every performance sample. For each contrast/gender, include a competition in equal-competition performance and fixed-competition inference if it has at least one valid paired OOS fixture over the complete candidate OOS period. Competitions with no paired fixtures remain in coverage denominators and are listed as unavailable for that contrast. If no competition is eligible, mark the contrast unavailable. One eligible competition may yield a clearly labeled conditional estimate and fixed-competition temporal interval, but no hierarchical competition-resampling inference.

## Statistical inference

The primary point estimate is the unweighted mean of competition-specific mean paired differences. Match-weighted pooled paired differences are complementary. Report competition and season summaries, pairwise and all-configuration fixture intersections, and full-denominator coverage separately. No independent-fold standard errors: adjacent folds can share most of their training history.

Use 10,000 bootstrap replicates with `numpy.random.Generator(numpy.random.PCG64(numpy.random.SeedSequence([seed_root, family_code, metric_code, gender_code, block_days])))`. Family codes are H1=1, H2=2, H3=3, pairwise-depth=4 and individual-weighting=5; metric codes are Log Loss=1 and RPS=2; gender codes are men=1 and women=2. Fixed-competition temporal inference uses root seed `20261230`; hierarchical competition-resampling sensitivity uses `20261231`. Primary blocks have 28 calendar days; use 7-, 14- and 56-day sensitivity blocks. The fixed anchor is Monday `1970-01-05`; block id is `floor((fixture_date-anchor).days / block_days)`.

For each contrast-eligible competition, construct the full integer block sequence from the first to last candidate OOS fixture date, not just occupied or successful-pair weeks. This preserves off-season and other empty calendar intervals. In each replicate sample with replacement exactly as many block IDs as occur in that full sequence. Every sampled block contributes all paired fixture differences assigned to it, with multiplicity; an empty block contributes zero fixtures. Blocks can cross cycle and fold boundaries. Do not compact empty dates or occupied blocks.

For primary fixed-competition inference, draw a separate block sample within each eligible competition, compute its resampled mean difference, then equally average the competition means. A replicate is invalid if any eligible competition has no paired fixture after its block draw. Do not redraw invalid replicates. Report valid and invalid counts. If more than 5% of the 10,000 replicates are invalid, report the point estimate and coverage but suppress both bootstrap p-value and confidence interval. Otherwise report the pointwise percentile 95% interval with linear quantile interpolation. For the two-sided null-centered p-value, use `null_b = theta_star_b - theta_hat`, tolerance `1e-14 * max(1, abs(theta_hat))`, and `(1 + count(abs(null_b) >= abs(theta_hat)-tolerance))/(B_valid+1)`. Holm adjusts p-values within the registered families; intervals remain pointwise.

Hierarchical sensitivity samples the contrast-eligible competitions with replacement, then samples full-span calendar blocks with replacement inside each selected competition. A repeated selected competition is a repeated cluster contribution. Empty blocks are handled as above; a replicate is invalid if any sampled cluster has no paired fixture. Use the same replicate count, block lengths and deterministic family/metric/gender/block seed construction with root `20261231`. Report hierarchical results separately; the primary fixed-competition bootstrap conditions on the observed competitions.

## Explanatory covariates

Keep the v0.2 exploratory covariates: nominal training count, positive-weight count, realized history span, competition- and team-level ESS, cold-start indicators/frequency, off-season and competition-break gaps, scoring rate, draw/low-score characteristics, and season-to-season changes in scoring/competitive patterns. Define all transformations before examining OOS associations. Report counts, spans and ESS in raw units and with `log1p`; standardize continuous covariates within gender using preflight/training information only and include missingness indicators. Compute ESS as `(sum(w))^2/sum(w^2)` from positive weights, separately for competition and each prediction team. ESS is not the number of independent observations. Associations are exploratory; do not make causal gender claims.

## Runtime benchmark boundary

After the freeze, benchmark only the validation-cycle dates of Premier League (E0), League One (E2), MLS (USA), Liga F (ESP), Damallsvenskan (SWE) and A-League Women (AUSW). Select the earliest, median-date and latest distinct fixture dates in each configured validation cycle; evaluate all 20 configurations at each of the 18 dates (360 logical fit requests). Measure fit time by config/training size, convergence/technical errors, RSS, workers 1/2/4, cache-key reuse, and atomic checkpoint/restart behavior. Fit models only; do not predict outcomes or calculate/open any predictive metric. Write temporary checkpoint/cache files to local `/private/tmp` (or equivalent outside the iCloud workspace); copy only technical summaries/results into the repository. This benchmark is not an experiment and does not include full validation or OOS fitting.

## Freeze and reproducibility

The protocol becomes frozen only when the v1 validator passes every registered integrity check. The [machine-readable configuration](../config/study5_protocol_v1.0.0.json), [hypothesis/multiplicity matrix](../results/tables/study5_research_protocol/v1.0.0/hypothesis_multiplicity_matrix.csv), [selection preflight](../results/tables/study5_research_protocol/v1.0.0/validation_selection_preflight.csv), validation report and SHA-256 reproducibility manifest are part of the frozen record. The manifest pins source result files, configuration, affected v0.2 preflight matrices, protocol and code sources, dependency versions and RNG seeds. The benchmark has its own execution manifest and technical report. No model or benchmark results are part of the protocol freeze itself.
