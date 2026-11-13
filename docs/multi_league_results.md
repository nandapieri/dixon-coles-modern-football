# Multi-League Statistical Evaluation

## Scope and method

E0 (Premier League), SP1 (La Liga), D1 (Bundesliga), I1 (Serie A), and F1
(Ligue 1) are evaluated independently. Development: 2020/21–2023/24;
validation: 2024/25; test: 2025/26. No 2026/27 records enter modelling.
E0 is imported from Task 06 with its fixed xi=0.005; neither its fits nor tuning
are rerun, and all E0 artifacts and historical snapshots remain unchanged.

All leagues use the same penaltyblog Poisson and Dixon-Coles definitions,
optimizer settings, and normalized 0–19 goal grid. Models refit per calendar date
on that league's strictly earlier completed matches. Same-day results never enter
each other's fits. Earlier validation/test results become eligible at later dates
within their respective expanding-window evaluation. No cross-league training is used.

The fixed decay grid is 0, 0.0009, 0.0018, 0.0036, 0.005, 0.007 per day,
with library weights exp(-xi × age in days). New-league decay is chosen by minimum
validation log loss, frozen before loading that league's test outcomes. RPS is
secondary, ordered H/D/A with the 1/(3-1) normalization. Exact selection ties
choose smaller xi. All eight validation configurations share the intersection of
successful fixtures; the three final configurations share a separate test
intersection within each league. No failed prediction is replaced or silently dropped.

## Decay selection and validation

| league | decay_xi | half_life_days | n_expected | n_predicted | n_scored | n_failed | log_loss | rps | upper_boundary |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E0 | 0.005 | 138.6 | 380 | 379 | 379 | 1 | 0.975639 | 0.200106 | False |
| SP1 | 0.0018 | 385.1 | 380 | 379 | 379 | 1 | 0.971758 | 0.195748 | False |
| D1 | 0.0009 | 770.2 | 306 | 296 | 263 | 10 | 1.030932 | 0.213562 | False |
| I1 | 0.0009 | 770.2 | 380 | 379 | 367 | 1 | 0.974535 | 0.191528 | False |
| F1 | 0.0018 | 385.1 | 306 | 306 | 306 | 0 | 0.974575 | 0.207767 | False |

Selected boundary optima: **None**. These remain grid limitations; no further
search was performed. Full candidate metrics are in `multi_league_decay_selection.csv`.
Validation metrics for the three final configurations (same eight-configuration
common sample within each league):

| league | model | decay_xi | n_scored | log_loss | rps |
| --- | --- | --- | --- | --- | --- |
| E0 | poisson | 0.0 | 379 | 1.014623 | 0.212659 |
| E0 | dixon_coles | 0.0 | 379 | 1.014765 | 0.212665 |
| E0 | dixon_coles_weighted | 0.005 | 379 | 0.975639 | 0.200106 |
| SP1 | poisson | 0.0 | 379 | 0.977766 | 0.197949 |
| SP1 | dixon_coles | 0.0 | 379 | 0.977828 | 0.197963 |
| SP1 | dixon_coles_weighted | 0.0018 | 379 | 0.971758 | 0.195748 |
| D1 | poisson | 0.0 | 263 | 1.032466 | 0.214533 |
| D1 | dixon_coles | 0.0 | 263 | 1.03218 | 0.214321 |
| D1 | dixon_coles_weighted | 0.0009 | 263 | 1.030932 | 0.213562 |
| I1 | poisson | 0.0 | 367 | 0.982291 | 0.192888 |
| I1 | dixon_coles | 0.0 | 367 | 0.978717 | 0.19262 |
| I1 | dixon_coles_weighted | 0.0009 | 367 | 0.974535 | 0.191528 |
| F1 | poisson | 0.0 | 306 | 0.975093 | 0.208884 |
| F1 | dixon_coles | 0.0 | 306 | 0.9792 | 0.209252 |
| F1 | dixon_coles_weighted | 0.0018 | 306 | 0.974575 | 0.207767 |

## Final test comparison

| league | model | decay_xi | n_expected | n_predicted | n_scored | n_not_scored | n_failed | fit_failure_dates | fit_failure_rows | log_loss | rps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E0 | poisson | 0.0 | 380 | 379 | 375 | 5 | 1 | 0 | 0 | 1.039798 | 0.211215 |
| E0 | dixon_coles | 0.0 | 380 | 375 | 375 | 5 | 5 | 1 | 4 | 1.03789 | 0.211135 |
| E0 | dixon_coles_weighted | 0.005 | 380 | 379 | 375 | 5 | 1 | 0 | 0 | 1.039759 | 0.210414 |
| SP1 | poisson | 0.0 | 380 | 379 | 379 | 1 | 1 | 0 | 0 | 0.992343 | 0.202141 |
| SP1 | dixon_coles | 0.0 | 380 | 379 | 379 | 1 | 1 | 0 | 0 | 0.991324 | 0.202129 |
| SP1 | dixon_coles_weighted | 0.0018 | 380 | 379 | 379 | 1 | 1 | 0 | 0 | 0.988111 | 0.201483 |
| D1 | poisson | 0.0 | 306 | 305 | 249 | 57 | 1 | 0 | 0 | 1.008362 | 0.200656 |
| D1 | dixon_coles | 0.0 | 306 | 274 | 249 | 57 | 32 | 10 | 31 | 1.001656 | 0.200151 |
| D1 | dixon_coles_weighted | 0.0009 | 306 | 280 | 249 | 57 | 26 | 10 | 25 | 1.001785 | 0.199869 |
| I1 | poisson | 0.0 | 380 | 379 | 377 | 3 | 1 | 0 | 0 | 0.988507 | 0.201032 |
| I1 | dixon_coles | 0.0 | 380 | 377 | 377 | 3 | 3 | 2 | 2 | 0.987948 | 0.200985 |
| I1 | dixon_coles_weighted | 0.0009 | 380 | 379 | 377 | 3 | 1 | 0 | 0 | 0.987725 | 0.200639 |
| F1 | poisson | 0.0 | 306 | 305 | 305 | 1 | 1 | 0 | 0 | 0.998029 | 0.206492 |
| F1 | dixon_coles | 0.0 | 306 | 305 | 305 | 1 | 1 | 0 | 0 | 0.997419 | 0.206476 |
| F1 | dixon_coles_weighted | 0.0018 | 306 | 305 | 305 | 1 | 1 | 0 | 0 | 0.999037 | 0.206952 |

`n_expected` counts all fixtures; `n_predicted` counts that configuration's valid
predictions; `n_scored` is the shared within-league intersection; `n_not_scored`
also includes valid predictions omitted because another configuration failed.
`n_failed` counts missing probability vectors. `fit_failure_dates` counts failed
fits per configuration; a date-wise failure can affect several match rows.

## Failures and coverage limitations

| phase | league | status | error | configuration_match_rows |
| --- | --- | --- | --- | --- |
| validation | D1 | fit_failed | ValueError: Optimization failed with message: Iteration limit reached | 67 |
| validation | D1 | prediction_failed | ValueError: Both teams must have been in the training data. | 16 |
| validation | D1 | prediction_failed | ValueError: goal_matrix contains negative probabilities | 2 |
| validation | E0 | prediction_failed | ValueError: Both teams must have been in the training data. | 8 |
| validation | I1 | fit_failed | ValueError: Optimization failed with message: Iteration limit reached | 17 |
| validation | I1 | prediction_failed | ValueError: Both teams must have been in the training data. | 8 |
| validation | SP1 | prediction_failed | ValueError: Both teams must have been in the training data. | 8 |
| test | D1 | fit_failed | ValueError: Optimization failed with message: Iteration limit reached | 56 |
| test | D1 | prediction_failed | ValueError: Both teams must have been in the training data. | 3 |
| test | E0 | fit_failed | ValueError: Optimization failed with message: Iteration limit reached | 4 |
| test | E0 | prediction_failed | ValueError: Both teams must have been in the training data. | 3 |
| test | F1 | prediction_failed | ValueError: Both teams must have been in the training data. | 3 |
| test | I1 | fit_failed | ValueError: Optimization failed with message: Iteration limit reached | 2 |
| test | I1 | prediction_failed | ValueError: Both teams must have been in the training data. | 3 |
| test | SP1 | prediction_failed | ValueError: Both teams must have been in the training data. | 3 |

Failure counts in this diagnostic table are configuration-match rows, not distinct
fixtures. Unknown teams have no eligible historical E0/SP1/D1/I1/F1 observations
in their respective league; no strength is invented. Convergence failures and
invalid grid/prediction failures retain explicit messages. These exclusions can
selectively omit difficult fixtures, so scores need not represent complete-season
performance. Common samples differ by league and between validation and test.

## Descriptive cross-league observations

Weighted Dixon-Coles has numerically lower test log loss than Poisson in
**4/5 leagues** and lower RPS in **4/5**. Unweighted Dixon-Coles
has numerically lower log loss than Poisson in **5/5**. These counts are
descriptive comparisons, not significance tests or evidence of general superiority.
Absolute league metrics concern different fixtures/outcome distributions and do
not by themselves establish that a league is easier to predict.

No pooled five-league metric is reported and no league metrics are averaged.
Thus all comparisons retain league-specific common samples without an implicit
league-weighting scheme. The two figures use a zero baseline and show test log
loss and RPS by league/model; they do not show uncertainty intervals.

## Reproduction and integrity

Run all cells in `notebooks/04_multi_league_evaluation.ipynb` with `.venv` from
the root or `notebooks/`; run `python -m pytest` for the full test suite.
`models.py` reuses the existing fit/predict/expanding-window functions with an
explicit single-league guard. `evaluation.py` retains the existing scoring rules.
Raw/prepared dataset and E0 output hashes are verified before and after execution.
All expected fixtures retain rows with status/error and historical-training
fingerprints. No model definitions, likelihoods, or optimizer settings were changed.

The three aggregate CSVs and this report can be versioned. Match-level test
predictions remain local in Git-ignored `results/tables/multi_league_test_predictions.csv`;
validation predictions and a provenance/cohort manifest remain under
Git-ignored `data/processed/`. Original E0 results and historical files are preserved.
Model assumptions, promoted-team coverage, a small validation grid, and numerical
convergence remain limitations. The previously examined E0 test season is not an
independent confirmatory dataset. Calibration, statistical inference, robustness
analysis, betting comparisons, and manuscript writing have not been undertaken.
