# Study 5 protocol revision summary: v0.1 to v0.2

Version 0.2 implements the supplied methodological decisions while keeping the protocol open for review.

- Preserves all 38 competitions, 144 candidate OOS folds, seven historical windows, and the Dixon–Coles estimator. Adds archive-realized depth, full-window availability, positive-support counts and exact training-history fingerprints; keeps early partial-window folds and adds a full-window sensitivity.
- Separates known incomplete cycles from cycles whose completeness is unverified. Keeps valid scored rows from flagged cycles in primary histories and adds a flagged-cycle exclusion sensitivity. Adds prior-study exposure disclosure and avoids claiming fully independent replication.
- Preserves 20 unique configurations and replaces the archive-relative linear taper with four finite-horizon day-based tapers. Specifies that zero-weight rows are removed before team support and model construction.
- Defines five validation selection strategies, strategy-specific common successful validation intersections, proposed adequacy and deterministic tie rules, unavailable selection handling, fixed selection and rolling reselection. It does not let short windows enter the weighting-family selector and reuses stored predictions.
- Registers primary contrast groups, complementary comparison sets, explicit Holm-family dimensions, equal-competition primary aggregation and match-weighted complementary aggregation. Separates fixed-competition temporal bootstrap from hierarchical competition resampling and defines 28/14/7-day calendar-block analyses.
- Adds competition- and team-level ESS, effective counts, realized history span and cold-start reporting; corrects the future squad-continuity hypothesis.
- Updates preflight/workload reporting to include validation and rolling reselection. Proposes (but does not run) a small runtime benchmark, bounded parallelism, checkpoints and resume behavior.

## Pre-fit findings

The candidate universe remains 30 men's competitions/120 OOS folds and 8 women's competitions/24 OOS folds. Validation/OOS denominators are 9,320/36,864 men's fixtures and 1,074/3,560 women's fixtures. Uniform 3-month history is nonempty for 99.62% of men's and 98.42% of women's candidate fixtures; 6 months is nonempty for 99.99% and 99.72%. The 180-day linear taper has empty positive support on 5 men's and 14 women's fixtures; all expanding exponential and season-geometric candidates have nonempty support throughout these candidate fixtures.

Across all 20 configurations, the initial-validation and OOS forecast output inventory is 186,400 + 737,280 rows for men and 21,480 + 71,200 for women. Date/configuration fit requests with positive support are 302,888 men and 34,776 women; exact history/weight fingerprint deduplication reduces these to 289,104 and 32,533 unique mathematical histories. Runtime, convergence and successful forecast intersections are not known because no models were fitted. Candidate fixture intersections in the preflight use nonempty training support only.

The [v0.2 directory](../results/tables/study5_research_protocol/v0.2/) contains the configuration, fold, coverage, workload, cycle-role/prior-exposure, validation selection, history fingerprint, candidate intersection, team observation, team ESS, rolling-reselection, hypothesis/multiplicity and decision-register matrices. Scripts used to build the pre-fit matrices are `study5_protocol_preflight_v02.py`, `study5_protocol_finalize_v02.py` and `study5_team_summary_v02.py`.

Open items are listed in the v0.2 decision register. No OOS results were used to resolve them; no model, benchmark or experiment was executed.
