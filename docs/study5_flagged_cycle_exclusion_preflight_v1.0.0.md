# Study 5 — Flagged-Cycle Exclusion Sensitivity Preflight (Task 35B)

## Verification and frozen rule

The frozen scientific manifest and Task 31–35 artifact manifests passed verification. The Task 31 benchmark-script amendment was validated through its separate frozen amendment record. No model fits, predictions, dataset changes or protocol edits were performed.

The only registered genuinely incomplete scored cycle is **England — WSL — 2020/21** (131 scored match rows, 2020-09-05 to 2021-05-09). The documented reason is that one awarded 2020/21 WSL fixture has no played regulation score and is omitted from the played-score candidate archive. The sensitivity removes every archived WSL 2020/21 row from WSL training histories; it does not remove valid played-score rows from the primary analysis and does not reclassify other cycles whose completeness is unverified.

The OOS and initial validation fixture sets remain unchanged. The flagged cycle itself is not a Study 5 validation/OOS fold. WSL frozen evaluation cycles are:

| Cycle | Frozen role | Evaluation fixtures |
|---|---|---:|
| 2022/23 | initial_validation | 132 |
| 2023/24 | out_of_sample | 132 |
| 2024/25 | out_of_sample | 132 |

For every prediction date, same-day/future matches remain excluded, weights are recomputed by the frozen configuration, zero/nonpositive-weight rows are removed before team universe, ESS and fingerprint construction, and only the positive weighted payload enters exact equivalence. WSL validation selection must be rerun under both the 40-fixture primary and 100-fixture sensitivity with the frozen 80% fraction, candidate sets, ties and no-fallback rule. Fixed selection is reselected from the initial validation cycle; rolling selectors use only the immediately preceding completed cycle. OOS fixtures never select configurations.

## Fingerprint and prediction impact

The preflight recomputed existing fingerprints for every WSL date/configuration and confirmed agreement with archived Task 32 fingerprints before applying the exclusion. It then removed the flagged cycle and recomputed input and weighted-fit fingerprints without fitting. **1737 of 2800** WSL date/configuration inputs change. The affected configuration/date detail is in `wsl_date_configuration_fingerprint_changes.csv`; configuration and stage totals are in the adjacent workload tables.

Affected configurations are `exponential_xi_0.0009, exponential_xi_0.0018, exponential_xi_0.0036, exponential_xi_0.005, exponential_xi_0.007, season_gamma_0.25, season_gamma_0.5, season_gamma_0.75, season_gamma_0.9, uniform_expanding, linear_T_1460, uniform_36_months, linear_T_730, uniform_24_months, uniform_18_months`. In the forecast files, changed configurations affect **4876** fixture/configuration rows before reuse. **150** are backed by an archived row for the same date and canonical fixture with an exactly identical fit-cache key; **4726** need new predictions. These reuse counts require full fingerprint equality and frozen model-spec equality; configuration name alone is not a reuse criterion.

There are **1584** unique changed fit-cache keys. 22 match a key present in prior stored forecast records; 22 have exact same-date fixture forecast records. Model objects/parameters are not serialized in the repository. Therefore an elsewhere-only matching key is proof of mathematical fit equivalence but is not a loadable local fit artifact; the conservative local execution workload is **1562 unique fits**, with exact forecast rows reused where available. If the original external/scratch fit cache is recoverable and contains those exact fit objects, those jobs can be reused instead.

## Selection workload

The initial fixed selectors use WSL 2022/23 validation forecasts. Rolling selection for the 2023/24 OOS fold uses that same immediately preceding 2022/23 cycle; rolling selection for 2024/25 uses WSL 2023/24 forecasts. The table counts only changed selector-candidate date/configuration inputs in those frozen selection cycles.

| Selection strategy | Candidate configs | Changed candidate date/config rows | Candidate forecast rows to refresh | Exact fixture forecasts reusable | New prediction rows |
|---|---:|---:|---:|---:|---:|
| best_linear_horizon | 4 | 95 | 248 | 0 | 248 |
| best_overall_expanding_weight | 14 | 595 | 1568 | 53 | 1515 |
| best_positive_exponential | 5 | 250 | 660 | 0 | 660 |
| best_season_geometric | 4 | 200 | 528 | 0 | 528 |
| best_uniform_window | 7 | 158 | 417 | 143 | 274 |

After those forecasts are available, recompute candidate-specific successful intersections, 40/100 adequacy, fixed selections and chronological rolling ledgers. Re-evaluate the same fixed and rolling strategy fixture pairs with the existing OOS fixtures; preserve unavailable selections and all failure rows. Then rerun the registered statistical inference for the flagged-history sensitivity using the frozen metric, block, seed, invalid-draw and Holm rules. Do not compare the sensitivity to primary results on different fixtures without reporting the relevant paired intersection and coverage.

## Cost and limitations

The frozen runtime benchmark measured 4.72× wall-time speedup from one to two workers on its small representative batch. Applying the benchmark's configuration/training-size median fit times to the conservative new-fit inventory gives **0.11 minutes of ideal two-worker fit time**. This is a fit-only planning estimate, not an end-to-end estimate: the benchmark was small, and this calculation excludes prediction calls, selection aggregation, atomic checkpointing, data serialization and registered bootstrap inference. Actual wall time will be higher. `new_fit_runtime_estimate.csv` exposes each counted fit key and timing bin.

Removing the flagged rows can change the positive-weight team universe and create additional cold-start team slots. Across changed jobs, the largest increase is 1 fixture team slots; 12 jobs have any increase. This may change optimizer convergence and forecast availability; adequacy and coverage cannot be finalized until the sensitivity is actually fitted and reselection is rerun. Selection availability will be especially sensitive to the small WSL validation common samples. No competition is selected or excluded based on observed performance.

**Preflight conclusion:** the sensitivity is computationally feasible and restricted to WSL, while the repository-only conservative inventory is 1562 unique fit jobs plus 4726 new prediction rows. Task 35B does not begin those fits.
