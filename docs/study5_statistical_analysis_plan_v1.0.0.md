# Study 5 statistical analysis plan v1.0.0

**Freeze state:** frozen v1.0.0 at 2026-12-28T21:08:50Z. No accuracy or OOS result can amend this plan.

## Outcome, pairing and sign

Log Loss is primary; RPS is secondary. For all contrasts, define the paired difference as `reference loss - candidate loss`; a positive value favors the candidate. Pair by gender, competition, cycle, date and canonical fixture key. A valid pair requires both forecast rows to exist and pass the frozen probability checks. Failed fits, failed predictions, empty histories and invalid probability vectors remain in full candidate denominators, with explicit reasons.

For a contrast, use that reference/candidate pair's successful intersection. For an all-configuration sensitivity, use the intersection across every required configuration. Report pair-specific intersections, all-configuration intersections, full-denominator coverage and convergence separately. Do not force the shortest window's support onto all comparisons. Repeat designated results on the finite-window-available sensitivity and the flagged-cycle-exclusion history sensitivity.

## Aggregation and competition availability

For every eligible competition, first calculate the arithmetic mean of its paired fixture differences across the full candidate OOS period. The primary estimate is the arithmetic mean of those competition means. The match-weighted complementary estimate is the sum of all paired differences divided by the total paired fixture count. Also show per-season and per-competition estimates. Do not treat 144 folds as independent observations.

Eligibility for a particular contrast is pair-specific: a competition enters its performance aggregate and fixed-competition bootstrap when it has at least one successful paired OOS fixture over the complete candidate OOS period. It remains in full-denominator operational coverage regardless. If no competition has a paired fixture, the contrast is unavailable, with the reason and denominator reported. If only one competition is eligible, report its conditional performance and temporal bootstrap result, label it single-competition, and mark hierarchical competition-resampling unavailable. No additional minimum-match threshold is imposed.

## Primary families and Holm correction

| Family | Registered candidate-minus-reference relationships | Tests per metric and gender |
|---|---|---:|
| H1 historical depth | 3, 6, 12, 18, 24, 36-month uniform and validation-selected best uniform, each versus uniform expanding | 7 |
| H2 temporal weighting | Validation-selected best exponential, best linear, best season-geometric and best overall, each versus uniform expanding | 4 |
| H3 cross-season stability | Rolling versus fixed for best uniform, exponential, linear, season-geometric and overall selection strategies | 5 |

Convert the relationships in the table to `reference loss - candidate loss`. For each H family, metric and gender stratum, apply one separate Holm step-down Bonferroni family. Log Loss H1/H2/H3 are the primary metric families; RPS H1/H2/H3 are separate secondary metric families. Report raw and Holm-adjusted p-values. The 95% bootstrap intervals are pointwise, not simultaneous Holm intervals.

Complementary families are separate from H1–H3: all 21 pairwise contrasts among the seven uniform histories, and each of the 13 individual nonuniform expanding-support configurations versus uniform expanding. Apply Holm separately by complementary research question, metric and gender. The six fixed-window-versus-expanding comparisons occur both in H1 and in the full 21-comparison depth family; disclose the overlap and do not substitute the latter's adjustment for H1. Treat any configuration chosen by OOS/test loss as descriptive and non-confirmatory.

## Validation selection and availability sensitivity

For each competition and selector, the candidate set is fixed in protocol JSON. Compute the successful validation fixture intersection within that set. A primary selector is available only if the intersection has at least 40 fixtures and at least 80% of all scored candidate fixtures in that validation cycle. Run a separate threshold sensitivity with a minimum 100 successful common fixtures and the same 80% fraction. A selector unavailable under a rule produces no selected configuration or selected-strategy contrast under that rule. Never fall back to another selector or use OOS performance.

Order successful validation fixtures by canonical fixture key and compute unrounded arithmetic mean Log Loss. The near-minimum tie set is all candidates within absolute `1e-12` of the lowest candidate mean. Within-family tie order: longer uniform window (expanding longest), smaller `xi`, larger `T`, larger `gamma`. Overall tie order: uniform expanding if present; then the highest arithmetic mean competition-level ESS across the exact shared successful validation fixtures; then lexical configuration ID ascending. Fixed selection chooses once from the initial validation cycle. At each OOS origin, rolling selection uses only the immediately preceding completed cycle's stored candidate predictions, with the same adequacy rules. No OOS score selects any configuration.

Selection sensitivity changes only the 40 versus 100 successful-common-fixture adequacy threshold. Keep the 80% fraction, candidate set, loss, tie tolerance and tie order fixed. Report availability, selected configuration, paired estimates and coverage under both thresholds. The 100-fixture sensitivity does not add another confirmatory multiplicity family and cannot replace the primary 40-fixture H-family decision.

## Fixed-competition temporal bootstrap

For each contrast/metric/gender, first freeze its eligible competition set from the full-period successful pair sample. Block IDs use `floor((date - 1970-01-05).days / L)` for `L=28` primary and `L∈{7,14,56}` sensitivities. The anchor is Monday 1970-01-05. Each competition's resampling frame includes every integer block ID from its first through last candidate OOS fixture date, including unoccupied calendar intervals and blocks with no valid pair for the contrast. This calendar is contrast-independent within the competition.

For a replicate, draw with replacement exactly the number of block IDs in that competition's full calendar span. Each sampled occupied block contributes all successful paired fixture differences inside it and preserves duplicate draws. Empty sampled blocks contribute no fixtures; blocks can span seasons and folds. Resample competitions independently for the fixed-competition primary procedure. Compute each eligible competition's resampled mean and average those means equally. A replicate is invalid if any eligible competition contributes zero paired fixtures. Do not redraw.

Use 10,000 replicates with `numpy.random.Generator(numpy.random.PCG64(numpy.random.SeedSequence([root, family_code, metric_code, gender_code, block_days])))`. Codes: roots 20261230 fixed-competition and 20261231 hierarchical sensitivity; family H1=1, H2=2, H3=3, complementary depth=4, individual weighting=5; metric Log Loss=1/RPS=2; gender men=1/women=2. Record each full seed component tuple, bit generator, block length, valid count and invalid count.

Report pointwise 2.5% and 97.5% percentiles of the uncentered bootstrap estimate distribution, using linear interpolation. Center the bootstrap under the null by `null_b = theta_star_b - theta_hat`. With `tol=1e-14*max(1,abs(theta_hat))`, the two-sided p-value is `(1 + count(abs(null_b) >= abs(theta_hat)-tol))/(B_valid+1)`. This is a null-centered p-value with plus-one correction. If more than 5% of all requested replicates are invalid, retain the point estimate and report valid/invalid counts but suppress both the p-value and interval.

## Hierarchical competition-resampling sensitivity

As a sensitivity only, sample the contrast-eligible competition set with replacement, taking the original number of eligible competitions. Within each sampled competition draw its calendar blocks as above and compute its resampled mean. Average the selected competition means, counting repeated sampled competitions repeatedly. Use the 20261231 seed root, 10,000 replicates and the same block lengths and invalid rule. Report this as between-competition resampling sensitivity, distinct from fixed-competition temporal inference. If fewer than two competitions enter a contrast, mark hierarchical resampling unavailable.

## Explanatory analysis and multiplicity boundary

Retain the predeclared v0.2 exploratory covariates and transformations. Competition ESS and each prediction team's ESS use only positive training weights and `(sum w)^2/sum(w^2)`. Report nominal count, positive count, realized span, both ESS levels and cold-start indicators. ESS is not an independent sample size. Keep associations exploratory; cluster any repeated competition-season descriptive regression at competition and disclose the small competition count. Make no causal gender claim. Do not adjust covariate exploration into the primary confirmatory families or use it to change configuration selection.

## Runtime benchmark

The technical benchmark is not an evaluation: fit candidate validation histories only, do not call prediction methods, calculate loss, inspect observed result metrics, or include any OOS date. Runtime/convergence/failure data are operational measurements and are not predictive findings. Its six competitions, 18 date anchors, 20 configurations, worker counts, cache key, memory sampling and checkpoint recovery are fixed in the protocol. The benchmark report and manifest must not contain prediction accuracy, Log Loss, RPS or model-selection outcomes.
