# Extended Model Evaluation Across Scoring Environments

## Fixed design

The expanded cohort consists of Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Argentina Primera División, Segunda División, Serie B, Primeira Liga, League One, Eredivisie and 2. Bundesliga. The seven additions are the approved Task 10 shortlist. [Pre-test scoring profiles](../results/tables/scoring_profiles_pretest.csv)

Development ends before 1 July 2024. Validation extends through 30 June 2025 and test through 30 June 2026. European partitions use the original season labels and the split table includes a check against the calendar boundaries. Argentina uses the calendar dates and retains its tournament and provider season identifiers. The study ends with the 2026 Apertura.

The original penaltyblog Independent Poisson and Dixon–Coles model classes use date-wise expanding windows, SLSQP with analytic gradients, the original 1,000-iteration and `ftol=1e-8` settings, and the normalized 0–19 score matrix. Each date uses the same strictly earlier fixtures for all configurations. Team strengths become available only after a team's first historical appearance for that competition. Earlier validation and test fixtures enter later fits as their outcomes become available. Source dates determine the day boundary. Failed fits and predictions retain explicit status and error fields.

New leagues compare six daily decay values (0, 0.0009, 0.0018, 0.0036, 0.0050 and 0.0070) on the intersection of valid predictions across the two baselines and six weighted candidates. Validation log loss selects the value, with ties resolved by smaller decay. The five original selections are imported from their archives. All selections are written before test fitting starts. Zero decay has an infinite half-life.

The original test replay is used to retrieve rho, scoring rates and exact-score probabilities, which are absent from the archives. The archive supplies the original outcomes, 1X2 probabilities and fit statuses. Replay checks compare status and successful probabilities for every fixture and require identical fixture and training history fingerprints. The absolute probability tolerance is `1e-8`. A status or probability mismatch marks the entire configuration/date as unverified for the original diagnostic comparison. The archived and recomputed test log loss, RPS and coverage are checked against the original aggregate tables. The original validation fit parameters remain unavailable.

## Argentina's competition and team structure

The source lists Colón under `Colon Santa FE` and `Colon Santa Fe`. These case variants are modeled as the same club, and the original source names are kept on prediction rows. The distinct Estudiantes and Gimnasia clubs retain separate identities. The sample includes each validated tournament and the 2023 relegation playoff. The 2026 Apertura includes 254 of 255 fixtures because the source omits Estudiantes–Lanús. [Task 10 source audit](scoring_profile_analysis.md) · [Argentine club history](https://rsssf.org/tablesa/argclub.html) · [2023 results](https://www.rsssf.org/tablesa/arg2023.html)

The 2021–24 league tournaments are single-round-robin competitions. The contemporaneous league cups combine group phases and knockout matches, and the 2020 Copa Diego Maradona had multiple group phases before its final. The 2025 and 2026 Apertura/Clausura each combine a zonal stage and a 16-team knockout bracket. In the test set, the 2025 Clausura knockout matches run from 22 November to 14 December in source dates. The 2026 Apertura knockouts run from 9 to 24 May. Each bracket has 15 fixtures. The 2025 Clausura final, Racing–Estudiantes, and the 2026 Apertura final, River–Belgrano, were played at neutral venues. The 2025 Apertura final and the 2023 Gimnasia–Colón relegation playoff are further neutral-site examples in the training data. [2020–24 cup history](https://rsssf.org/tablesa/argcuphist.html) · [2025 fixture archive](https://www.rsssf.org/tablesa/arg2025.html) · [2026 fixture archive](https://www.rsssf.org/tablesa/arg2026.html)

Venue and stage are absent from the Football-Data CSV and were verified selectively from fixture records. To match the original model and keep the sample intact, the designated home side receives the standard fitted home effect even in documented neutral fixtures. The constant home-effect and team-strength assumptions therefore span multiple tournament formats and may be imperfect in Argentina. Some source dates fall on the day after the local kickoff. The cutoff and training histories use the source's dates throughout.

## Reading the outputs

Primary test comparisons use the three-model common sample for each competition. Each pairwise delta uses its own two-model intersection and equals baseline loss minus candidate loss. Relative improvement divides that delta by the baseline loss. Competition characteristics in the consolidated table are the untouched Task 10 pre-test summaries.

The rho history has one row per model fit and date, including status and training size. Test summaries use successful estimates, with original replays included where verified. The historical trajectory is recorded in `rho_fit_history.csv`, and the summary compares the first and second halves of successful prediction dates. Validation rho distributions for the seven new leagues are organized by decay configuration.

Exact-score diagnostics use fixtures where all three models have valid exact-score predictions. They report counts, probabilities and observed-minus-expected gaps as proportions. The `same_rates_rho_off` rows use the fitted Dixon–Coles rates on the same 0–19 grid with rho set to zero. This isolates the correction from the differences in rates estimated by independently fitted models. The correction redistributes probability among the four cells while preserving their total mass to numerical precision at fixed rates. Fit-level rho and event-level calibration gaps describe different quantities from predictive loss.

## Reproduction

Run `notebooks/08_extended_model_evaluation.ipynb` with the project environment. Date-level checkpoints under `data/processed/extended_evaluation_cache/` are keyed on the input rows, model settings, dependency versions and fitting code. Checkpoints include failed attempts and permit an interrupted run to resume at the next uncached date. Match-level predictions are local under the existing project convention. The Task 11 outputs are isolated in the dedicated results directories.

## Results

The test set contains **4,573 eligible fixtures** and **13,719 model–fixture rows**, including explicit failure rows. The calendar checks found zero European split discrepancies. The table gives eligible counts followed by the number on the three-model common test sample. Test log loss and RPS are reported as Poisson, unweighted Dixon–Coles and time-weighted Dixon–Coles in that order. Split dates and tournament identifiers for every competition are in the [split table](../results/tables/extended_evaluation/data_split_summary.csv).

| Competition | Development / validation / test | Common test | Decay per day | Half-life (days) | Log loss A / B / C | RPS A / B / C |
| --- | --- | --- | --- | --- | --- | --- |
| Premier League | 1520 / 380 / 380 | 375 | 0.0050 | 138.6 | 1.03980 / 1.03789 / 1.03976 | 0.21122 / 0.21114 / 0.21041 |
| La Liga | 1520 / 380 / 380 | 379 | 0.0018 | 385.1 | 0.99234 / 0.99132 / 0.98811 | 0.20214 / 0.20213 / 0.20148 |
| Bundesliga | 1224 / 306 / 306 | 249 | 0.0009 | 770.2 | 1.00836 / 1.00166 / 1.00178 | 0.20066 / 0.20015 / 0.19987 |
| Serie A | 1520 / 380 / 380 | 377 | 0.0009 | 770.2 | 0.98851 / 0.98795 / 0.98773 | 0.20103 / 0.20098 / 0.20064 |
| Ligue 1 | 1446 / 306 / 306 | 305 | 0.0018 | 385.1 | 0.99803 / 0.99742 / 0.99904 | 0.20649 / 0.20648 / 0.20695 |
| Argentina Primera División | 2070 / 564 / 509 | 473 | 0.0018 | 385.1 | 1.08586 / 1.08224 / 1.08500 | 0.21653 / 0.21604 / 0.21665 |
| Segunda División | 1848 / 462 / 462 | 460 | 0.0018 | 385.1 | 1.07722 / 1.07834 / 1.06395 | 0.23090 / 0.23096 / 0.22629 |
| Serie B | 1520 / 380 / 380 | 378 | 0.0018 | 385.1 | 1.05617 / 1.05016 / 1.04377 | 0.20965 / 0.20900 / 0.20565 |
| Primeira Liga | 1224 / 306 / 306 | 305 | 0.0000 | inf | 0.91336 / 0.91558 / 0.91558 | 0.17309 / 0.17327 / 0.17327 |
| League One | 2208 / 552 / 552 | 549 | 0.0036 | 192.5 | 1.06114 / 1.06065 / 1.05415 | 0.22365 / 0.22361 / 0.22072 |
| Eredivisie | 1224 / 306 / 306 | 304 | 0.0000 | inf | 0.99986 / 0.99780 / 0.99780 | 0.20044 / 0.20021 / 0.20021 |
| 2. Bundesliga | 1224 / 306 / 306 | 306 | 0.0009 | 770.2 | 1.05237 / 1.05260 / 1.05034 | 0.22661 / 0.22658 / 0.22619 |

Pairwise deltas compare baseline and candidate on their pairwise common sample. Positive values mean lower loss for the candidate. The CSV also gives relative improvements and paired denominators. [Pairwise differences](../results/tables/extended_evaluation/pairwise_performance_differences.csv)

| Competition | Poisson → DC Δ log loss | DC → weighted Δ log loss | Poisson → DC Δ RPS | DC → weighted Δ RPS | Median rho B / C |
| --- | --- | --- | --- | --- | --- |
| Premier League | +0.001908 | -0.001869 | +0.000080 | +0.000722 | -0.0107 / -0.1011 |
| La Liga | +0.001019 | +0.003213 | +0.000012 | +0.000646 | -0.0285 / -0.0023 |
| Bundesliga | +0.005506 | -0.000128 | +0.000346 | +0.000282 | -0.1339 / -0.1200 |
| Serie A | +0.000559 | +0.000223 | +0.000048 | +0.000345 | -0.0675 / -0.0577 |
| Ligue 1 | +0.000611 | -0.001619 | +0.000016 | -0.000477 | -0.0555 / -0.0046 |
| Argentina Primera División | +0.003620 | -0.003090 | +0.000492 | -0.000652 | -0.0863 / -0.1120 |
| Segunda División | -0.001127 | +0.014388 | -0.000064 | +0.004669 | -0.0302 / -0.0182 |
| Serie B | +0.006010 | +0.006392 | +0.000641 | +0.003349 | -0.1232 / -0.1252 |
| Primeira Liga | -0.002217 | +0.000000 | -0.000176 | +0.000000 | +0.0295 / +0.0295 |
| League One | +0.000494 | +0.006495 | +0.000042 | +0.002890 | +0.0114 / +0.0419 |
| Eredivisie | +0.002052 | +0.000000 | +0.000226 | +0.000000 | -0.0560 / -0.0560 |
| 2. Bundesliga | -0.000231 | +0.002262 | +0.000035 | +0.000386 | -0.0711 / -0.0651 |

- Pair A, log loss improved in 5/5 original and 4/7 additional competitions.
- Pair A, rps improved in 5/5 original and 5/7 additional competitions.
- Pair B, log loss improved in 2/5 original and 4/7 additional competitions.
- Pair B, rps improved in 4/5 original and 4/7 additional competitions.

Argentina's unweighted Dixon–Coles log-loss gain was 0.00362 (0.33%) over Poisson. Weighting selected at 0.0018 per day increased log loss by 0.00309 on the Dixon–Coles pairwise sample. Segunda División and Serie B recorded larger gains from weighting. Primeira Liga and Eredivisie selected zero decay and their two Dixon–Coles predictions were identical on the common sample.

### Exact-score diagnostics

Argentina's exact-score common sample contains **473** matches. The table shows observed and model-averaged probabilities in percent. Signed and absolute differences, expected counts, and the same-rate rho-off comparison are in the [diagnostic table](../results/tables/extended_evaluation/low_score_diagnostics.csv).

| Argentina scoreline | Observed | Poisson | DC | Weighted DC |
| --- | --- | --- | --- | --- |
| 0-0 | 16.49% | 12.38% | 13.44% | 15.03% |
| 1-0 | 12.05% | 14.15% | 13.07% | 13.67% |
| 0-1 | 10.15% | 11.05% | 9.98% | 10.06% |
| 1-1 | 14.59% | 12.34% | 13.43% | 13.64% |
| combined | 53.28% | 49.93% | 49.92% | 52.40% |

- Unweighted Dixon–Coles reduced the absolute discrepancy relative to Poisson in 6 competitions for 0-0, 6 competitions for 1-0, 9 competitions for 0-1, 8 competitions for 1-1, 4 competitions for combined.
- Time-weighted Dixon–Coles reduced the absolute discrepancy relative to Poisson in 5 competitions for 0-0, 6 competitions for 1-0, 8 competitions for 0-1, 7 competitions for 1-1, 6 competitions for combined.

### Rho over time

| Competition | Model | Successful dates | Median | IQR | First / second half median |
| --- | --- | --- | --- | --- | --- |
| E0 | dixon_coles | 113 | -0.0107 | 0.01868 | -0.0029 / -0.0217 |
| E0 | dixon_coles_weighted | 114 | -0.1011 | 0.12312 | -0.0156 / -0.1390 |
| SP1 | dixon_coles | 144 | -0.0285 | 0.00467 | -0.0281 / -0.0308 |
| SP1 | dixon_coles_weighted | 144 | -0.0023 | 0.01898 | +0.0028 / -0.0143 |
| D1 | dixon_coles | 90 | -0.1339 | 0.00744 | -0.1345 / -0.1284 |
| D1 | dixon_coles_weighted | 90 | -0.1200 | 0.01405 | -0.1214 / -0.1113 |
| I1 | dixon_coles | 130 | -0.0675 | 0.01028 | -0.0754 / -0.0651 |
| I1 | dixon_coles_weighted | 132 | -0.0577 | 0.01963 | -0.0727 / -0.0538 |
| F1 | dixon_coles | 98 | -0.0555 | 0.00918 | -0.0582 / -0.0509 |
| F1 | dixon_coles_weighted | 98 | -0.0046 | 0.03001 | -0.0083 / -0.0010 |
| ARG | dixon_coles | 173 | -0.0863 | 0.00614 | -0.0855 / -0.0909 |
| ARG | dixon_coles_weighted | 173 | -0.1120 | 0.01830 | -0.1096 / -0.1201 |
| SP2 | dixon_coles | 158 | -0.0302 | 0.00306 | -0.0307 / -0.0298 |
| SP2 | dixon_coles_weighted | 158 | -0.0182 | 0.00868 | -0.0147 / -0.0205 |
| I2 | dixon_coles | 99 | -0.1232 | 0.00573 | -0.1260 / -0.1204 |
| I2 | dixon_coles_weighted | 99 | -0.1252 | 0.02381 | -0.1384 / -0.1165 |
| P1 | dixon_coles | 123 | +0.0295 | 0.00440 | +0.0290 / +0.0296 |
| P1 | dixon_coles_weighted | 123 | +0.0295 | 0.00440 | +0.0290 / +0.0296 |
| E2 | dixon_coles | 86 | +0.0114 | 0.00448 | +0.0089 / +0.0135 |
| E2 | dixon_coles_weighted | 86 | +0.0419 | 0.02217 | +0.0377 / +0.0487 |
| N1 | dixon_coles | 93 | -0.0560 | 0.00765 | -0.0570 / -0.0554 |
| N1 | dixon_coles_weighted | 93 | -0.0560 | 0.00765 | -0.0570 / -0.0554 |
| D2 | dixon_coles | 98 | -0.0711 | 0.00427 | -0.0703 / -0.0716 |
| D2 | dixon_coles_weighted | 98 | -0.0651 | 0.01086 | -0.0627 / -0.0679 |

The largest test IQR was 0.12312 in E0 under time-weighted Dixon–Coles. The largest difference between first- and second-half medians occurred in E0 under time-weighted Dixon–Coles (-0.0156 to -0.1390). [Fit history](../results/tables/extended_evaluation/rho_fit_history.csv)

### Optimization and coverage

Argentina's Poisson fit hit the iteration limit on 15 dates, affecting 34 fixtures. Two other rows per model were ineligible at prediction time because Gimnasia Mendoza and Estudiantes Río Cuarto had no earlier eligible history. Both Dixon–Coles variants fitted on all 173 test dates. In the archived Bundesliga evaluation, each Dixon–Coles variant failed to converge on 10 test dates. Segunda División's Poisson baseline failed on five validation dates. These are sample and numerical limitations under the unchanged optimizer settings.

| League | Configuration | Successful / attempted fits | Missing predictions | Coverage |
| --- | --- | --- | --- | --- |
| E0 | dixon_coles | 113 / 114 | 5 | 98.68% |
| E0 | dixon_coles_weighted_xi_0.005 | 114 / 114 | 1 | 99.74% |
| E0 | poisson | 114 / 114 | 1 | 99.74% |
| SP1 | dixon_coles | 144 / 144 | 1 | 99.74% |
| SP1 | dixon_coles_weighted_xi_0.0018 | 144 / 144 | 1 | 99.74% |
| SP1 | poisson | 144 / 144 | 1 | 99.74% |
| D1 | dixon_coles | 90 / 100 | 32 | 89.54% |
| D1 | dixon_coles_weighted_xi_0.0009 | 90 / 100 | 26 | 91.50% |
| D1 | poisson | 100 / 100 | 1 | 99.67% |
| I1 | dixon_coles | 130 / 132 | 3 | 99.21% |
| I1 | dixon_coles_weighted_xi_0.0009 | 132 / 132 | 1 | 99.74% |
| I1 | poisson | 132 / 132 | 1 | 99.74% |
| F1 | dixon_coles | 98 / 98 | 1 | 99.67% |
| F1 | dixon_coles_weighted_xi_0.0018 | 98 / 98 | 1 | 99.67% |
| F1 | poisson | 98 / 98 | 1 | 99.67% |
| ARG | poisson | 158 / 173 | 36 | 92.93% |
| ARG | dixon_coles | 173 / 173 | 2 | 99.61% |
| ARG | dixon_coles_weighted_xi_0.0018 | 173 / 173 | 2 | 99.61% |
| SP2 | poisson | 158 / 158 | 2 | 99.57% |
| SP2 | dixon_coles | 158 / 158 | 2 | 99.57% |
| SP2 | dixon_coles_weighted_xi_0.0018 | 158 / 158 | 2 | 99.57% |
| I2 | poisson | 99 / 99 | 2 | 99.47% |
| I2 | dixon_coles | 99 / 99 | 2 | 99.47% |
| I2 | dixon_coles_weighted_xi_0.0018 | 99 / 99 | 2 | 99.47% |
| P1 | poisson | 123 / 123 | 1 | 99.67% |
| P1 | dixon_coles | 123 / 123 | 1 | 99.67% |
| P1 | dixon_coles_weighted_xi_0 | 123 / 123 | 1 | 99.67% |
| E2 | poisson | 86 / 86 | 3 | 99.46% |
| E2 | dixon_coles | 86 / 86 | 3 | 99.46% |
| E2 | dixon_coles_weighted_xi_0.0036 | 86 / 86 | 3 | 99.46% |
| N1 | poisson | 94 / 94 | 1 | 99.67% |
| N1 | dixon_coles | 93 / 94 | 2 | 99.35% |
| N1 | dixon_coles_weighted_xi_0 | 93 / 94 | 2 | 99.35% |
| D2 | poisson | 98 / 98 | 0 | 100.00% |
| D2 | dixon_coles | 98 / 98 | 0 | 100.00% |
| D2 | dixon_coles_weighted_xi_0.0009 | 98 / 98 | 0 | 100.00% |

Failure messages distinguish convergence errors, new team eligibility, and invalid forecasts. The diagnostics retain the distinction between fit-date failures and fixture-level missing predictions. Lower coverage can change the set of fixtures represented by each common sample. [Optimization diagnostics](../results/tables/extended_evaluation/optimization_diagnostics.csv)

- E0 archive replay: 0 unverified configuration dates and maximum comparable outcome probability difference 0.
- SP1 archive replay: 0 unverified configuration dates and maximum comparable outcome probability difference 0.
- D1 archive replay: 0 unverified configuration dates and maximum comparable outcome probability difference 0.
- I1 archive replay: 0 unverified configuration dates and maximum comparable outcome probability difference 0.
- F1 archive replay: 0 unverified configuration dates and maximum comparable outcome probability difference 0.


## Verification

The executed notebook regenerated the results and five 300 dpi PNG figures from its date-level cache. Independent checks verified strictly earlier training dates, normalized outcome probabilities, one row per model and fixture, unique fit records, common-sample counts, fixed-rate low-score mass, and hashes of the existing result files. All original replay probabilities and statuses matched the archived predictions. The full automated suite passed **127 tests** with six dependency deprecation warnings from penaltyblog's NumPy array reshaping.

- [Consolidated model summary](../results/tables/extended_evaluation/cross_league_model_summary.csv)
- [Validation grid](../results/tables/extended_evaluation/validation_decay_results.csv) and [frozen decay parameters](../results/tables/extended_evaluation/selected_decay_parameters.csv)
- [Log loss](../results/figures/extended_evaluation/01_test_log_loss.png), [RPS](../results/figures/extended_evaluation/02_test_rps.png), [rho distributions](../results/figures/extended_evaluation/03_rho_distributions.png), [exact-score frequencies](../results/figures/extended_evaluation/04_low_score_frequencies.png) and [prediction coverage](../results/figures/extended_evaluation/05_prediction_coverage.png)

These results describe within-competition test performance and diagnostics. The cross-competition research question remains open.
