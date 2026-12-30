# Study 5 — Explanatory Analysis (Task 34)

## Preflight and interpretation boundaries

Frozen scientific manifest and Task 31–33 artifact manifests passed verification (25 frozen entries; 27, 23 and 45 prior artifacts). The Task 33 convention was verified: **fixed loss minus rolling loss; positive favors rolling**. No stored prediction was modified, no model was refit, and no dataset was acquired.

The archived match tables are reused under the existing competition identifiers. All prospective history, gap and previous-cycle scoring features use only archived matches strictly before each prediction date/target-cycle opening. Statistics from the completed OOS target cycle are explicitly retrospective diagnostics and are not deployable features. Match results are not used to infer squad continuity or player turnover.

The feature table contains 2,880 competition-season-configuration rows across 38 competitions (30 men's and 8 women's) and 144 OOS competition-season folds. The pairwise comparison table contains 4,896 competition-season comparisons; each predictive difference uses its comparison-specific successful fixture intersection.

## Feature definitions and availability

Training-depth, positive support, team observations, competition/team ESS, realised history span, positive-weight team count and cold-starts come from the stored Task 32 prediction diagnostics. Training diagnostics are summarized over distinct prediction dates; team observations/ESS use home and away fixture slots. Coverage remains a full candidate-fixture denominator. `feature_definition_and_availability_audit.csv` records timing, definitions and gender-specific missingness; `competition_season_configuration_features.csv` and `competition_level_explanatory_features.csv` retain raw feature units.

The registered count/span/ESS fields also have `log1p` columns where nonnegative. Prospective continuous features include `z_validation_*` values standardized within gender from validation-cycle feature rows only; the OOS outcomes do not set these centers or scales. Missingness indicators are retained. Current target-cycle scoring and schedule fields are labeled retrospective and are not standardized as prospective covariates.

Temporal features include the prior 365-day archived scoring profile, days since the previous match, historic date gaps and 30/60/90-day gap counts, preceding-cycle boundary gap, prior completed-cycle scoring rates and changes across the two previous completed cycles. Retrospective cycle tables add target-cycle goals, draw/low-score rates, team points-per-match dispersion and within-cycle schedule gaps.

## Information density and performance

`comparison_specific_performance_and_coverage.csv` contains the six fixed-window and 13 nonuniform comparisons against uniform expanding plus all 15 pairwise fixed-window contrasts. Positive Log Loss/RPS differences are reference loss minus candidate loss; positive values favor the candidate. Coverage differences are candidate minus reference and retain full denominators. `descriptive_associations_competition_season.csv` summarizes exploratory Spearman associations on repeated competition-season units; `descriptive_associations_competition_level.csv` first averages seasons within competition. Leave-one-competition-out ranges and the most influential competition are computed for registered key density, gap and scoring features. No p-values are used, and competition-seasons are not treated as independent competitions.

Short-versus-long history can be examined directly in the pairwise uniform-window rows, including 3/6/12/18/24 months versus 36 months. Associations are descriptive and may reflect availability/coverage as well as score differences. A missing paired metric means the comparison had no successful common fixture for that competition-season.

As one descriptive example, the competition-level Spearman association between the 3-month-versus-expanding Log Loss difference (expanding loss minus 3-month loss) and the 3-month positive-weight match count is 0.427 across 30 men's competitions and 0.263 across eight women's competitions. For men, the leave-one-competition-out range is 0.378–0.528; for women it is 0.000–0.468. This is compatible with information support relating to short-window performance, but the women's sample is small and the association does not establish a mechanism or causal effect.

## Temporal structure and numerical estimability

`retrospective_cycle_scoring_and_schedule.csv` reports competition-season match frequency, goals, draws, low scores, competitive balance and inter-date gaps. `prospective_historical_scoring_and_gap_by_prediction_date.csv` contains only information available before each OOS prediction date. `prior_cycle_scoring_changes.csv` gives prior completed-cycle values and changes. These expose season boundaries and breaks without using future matches as prospective covariates.

`competition_season_configuration_coverage_failures.csv` preserves candidate denominators and separate fit, empty-support and prediction-failure rows. `fit_failure_jobs_and_affected_forecasts.csv` separates unique failed fit jobs within each configuration from forecast rows affected; `fit_failure_job_identity_audit.csv` deduplicates by competition/date/fit-cache key across configurations where the frozen identifiers allow it. Invalid-grid error rows remain separately counted. Cold starts are reported as affected fixtures and home/away team slots, not treated as fit failures unless the forecast status records a fit failure.

## Selection stability

`selection_stability_associations_competition_season.csv` relates validation common-sample size/fraction, fold index, configuration changes and fixed-minus-rolling score differences; the competition-level table first aggregates seasons within competition. Within-family parameter changes remain in the native units for uniform months, exponential xi per day, linear days and season gamma in Task 33’s parameter detail; cross-family changes are reported in separate transition tables. No incompatible parameter units are pooled.

Fixed-minus-rolling Log Loss follows the registered sign convention, so positive favors rolling. The OOS score remains retrospective evaluation, not a feature or a deployment-selection criterion. No causal claim or new confirmatory hypothesis is made.

## Limitations

Women’s competition-level correlations have at most eight competition units and men’s at most 30; the realized complete-case count can be smaller. Competition-season rows repeat each competition over folds. Influence diagnostics are descriptive and can be unstable for small samples. Calendar/scoring features inherit the coverage and completeness limitations already documented in Tasks 28–32. ESS is a weighted information summary, not an independent observation count. No player-level continuity or turnover variable is present.

## Artifacts

All tables, four descriptive figures, the notebook and preflight are listed with hashes in `artifact_integrity_manifest.json`. Run from the repository root with `.venv/bin/python scripts/study5_explanatory_analysis_v1_0_0.py`. Formal inference and additional fitting sensitivities are not run in Task 34.
