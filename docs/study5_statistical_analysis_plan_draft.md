# Study 5 statistical analysis plan — draft for review

**Status:** Draft v0.1; not frozen and not executed. This plan uses the existing Study 3/4 evaluation and inference infrastructure and the Task 28/28B availability outputs. All outcomes below are prospective specifications.

## Estimands and outcome metrics

The primary predictive metric is multiclass Log Loss on H/D/A probabilities:

`LL_i = −log(p_i,observed)`; the reported estimate is the arithmetic mean across the stated fixture sample. Do not clip zero probabilities; the existing scorer returns infinite Log Loss for an observed outcome assigned probability zero.

Secondary predictive metric is the existing 3-category RPS:

`RPS_i = (1/2) Σ_{k=1}^{2} (Σ_{j≤k} p_ij − 1[Y_i≤k])²`.

Operational outcomes are expected fixtures, nonempty-history fixtures, fit-success dates, converged fits, prediction-success fixtures, failed fit rows/dates, failed prediction rows, failure reasons, raw score-grid mass and common-sample sizes. Coverage uses the full candidate OOS fixture denominator. Training-empty, unknown-team, optimizer and invalid-probability failures remain explicit; they are not silently excluded.

Primary paired contrasts:

- Experiment A: all 21 pairwise contrasts among the seven uniform history depths.
- Experiment B: each of the 13 nonuniform expanding-support candidates versus the shared uniform-expanding baseline.

Positive loss difference is defined as `LL_reference − LL_candidate`, so positive values favor the candidate. RPS uses the same direction. Report absolute losses and paired differences.

## Fixture intersections and denominators

Create a stable key from the existing canonical competition and source fixture key. Verify identical observed outcomes and one row per key/configuration. For each primary contrast, report its **pairwise successful-fixture intersection** (both configurations forecast successfully). Do not use the 3-month configuration as the only common-sample gate. For Experiment A, provide the full 7×7 pairwise intersection/contrast table. For Experiment B, compare each candidate to uniform expanding on that pair’s success intersection.

Also report the **all-configuration common sample** across all 20 unique configurations (seven depth configurations plus 13 additional nonuniform expanding configurations). This is a stringent secondary sensitivity, not the sole primary sample. For each configuration, report metrics on its own successful sample descriptively alongside full-denominator coverage. For every comparison publish expected, pairwise eligible, pairwise successful and all-configuration common counts by gender, competition and season.

Pairwise filtering of successes can induce selection if failure rates differ. Therefore jointly successful performance is conditional and must be read with separate coverage/convergence outcomes; also provide performance comparisons on a fixed candidate fixture universe with failed rows counted as unavailable rather than imputing a score.

## Summary levels

Publish these views independently for men and women:

1. **Match-weighted:** mean fixture loss difference over all eligible competitions in that gender sample; large competitions contribute more fixtures.
2. **Competition-weighted:** compute the paired effect within each competition, then give each competition equal weight. This is the primary population-level summary within each gender sample.
3. **Season-level stability:** within each competition and OOS cycle, report paired Log Loss/RPS differences, coverage and convergence; summarize mean, median, range and sign consistency across seasons. Also give equal-season-weighted within-competition and equal-competition/equal-season summaries.

Do not pool men's and women's fixtures into a single population estimate. Any side-by-side gender contrast is descriptive because competition membership, calendars, source quality and format differ.

## Configuration selection and information boundaries

Experiment A has no tuned hyperparameter. For Experiment B, only validation data may choose the family/parameter; compare candidates on identical successful validation fixtures. Then lock the choice before reading OOS scores. The fixed-configuration OOS results are primary. A separate rolling-reselection analysis uses only the completed cycle immediately preceding each test fold. Label it adaptive/prequential; prior OOS outcomes may become later validation data and fold estimates are dependent. Report each selected family/parameter and its validation cohort. Do not use OOS Log Loss, RPS, coverage or convergence to select a configuration, alter grids, or choose competitions.

All training rows must satisfy `match_date < prediction_date`. Forecast all same-day fixtures before adding same-day outcomes. A fixed H-month window includes `[prediction_date − H calendar months, prediction_date)`. Expanding history includes all permitted earlier rows. These rules apply to every fit, selection and explanatory feature.

## Inference and multiplicity

For each contrast, calculate fixture-level paired loss differences on the pairwise successful intersection. Use a paired moving temporal block bootstrap within competition, with 28-day calendar blocks as the proposed primary block and 7- and 14-day blocks as sensitivity. Within each sampled competition, draw moving blocks over its continuous chronological OOS timeline; blocks may span fold/season boundaries. Keep each block's configuration loss vectors aligned by fixture. For match-weighted summaries, resample temporal blocks within each competition and pool fixture differences; for equal-competition summaries, resample competitions and then temporal blocks within each selected competition. Do not treat seasons as independent clusters or independently resample configurations/fixtures. Use the Study 3/4 registered RNG/generator conventions and a Study 5-specific seed namespace to be fixed before execution. Derive two-sided centered bootstrap p-values using the existing centered-test implementation, and apply Holm adjustment to the declared families.

Report a 95% percentile interval for match-weighted effects and equal-competition effects. For equal-competition estimates, resample competitions and temporal blocks hierarchically; the small female competition count makes those intervals descriptive and potentially wide. In addition show competition-specific and season-specific effects. The OOS seasons within a competition share expanding histories and are temporally dependent; treating the continuous competition sequence as a dependent block process preserves this relationship better than resampling seasons independently. Rolling-reselection estimates have additional adaptive dependence and remain secondary.

Use two-sided alpha .05 for registered primary contrasts. Apply Holm correction across all Experiment A Log Loss pairwise tests for both gender strata together (42 tests) and across all Experiment B Log Loss comparisons for both strata together (26 tests). Apply Holm in separate, parallel families for RPS. Report unadjusted estimates, intervals, raw p-values and adjusted p-values. If family definitions or a smaller confirmatory contrast set are preferred, resolve them before fitting. Exploratory covariate associations are not part of confirmatory families and should be labelled exploratory; report effect sizes, uncertainty and multiplicity-adjusted p-values if numerous associations are shown.

## Explanatory models

Unit of analysis is competition-season. Candidate outcomes are the within-unit paired gain in Log Loss (and secondary RPS) against the relevant reference configuration. Candidate predictors are pre-fold information density/ESS, training matches per team, maximum inter-fixture gap, cold-start rate, baseline scoring profile and change in pre-fold scoring profile. Use continuous predictors, show scatterplots/rank correlations and report sensitivity to influential competitions. With only 8 women’s competitions, avoid overfit multivariable regression; any pooled model is exploratory and includes gender/sample descriptors without a causal interpretation. Define all transformations and feature windows before examining test association results.

## Failure and convergence reporting

No retries, parameter substitution or imputation. Keep exactly one row per expected fixture/configuration with `status`, optimizer/convergence detail, prediction error, training-row count, training date span and forecast grid diagnostics. Distinguish:

- empty training window;
- optimizer exception/nonconvergence;
- prediction exception (including unseen team identity);
- nonfinite, negative or improperly normalized probabilities;
- finite-grid score mass issues.

Report failure counts by configuration, competition, gender and season; investigate source/identity patterns without changing the registered primary data after seeing OOS outcomes. Any code fix requires a versioned amendment and rerun plan before inspecting resulting test performance.

## Reproducibility and version control

Before execution, pin a manifest of exact input paths/hashes, competition IDs/cycle roles, canonical team map, library versions, model settings, parameter grids, random seeds and code commit. Preserve all prior-study files. Save predictions, failures, metrics, intersections, bootstrap draws/intervals and selection manifests. The present draft and matrices are planning artifacts only; no data freeze, model fit or experiment has occurred.
