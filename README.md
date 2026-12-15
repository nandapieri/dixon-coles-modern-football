# Dixon-Coles in Modern Football: A Contemporary Statistical Evaluation

## 1. Project Overview

Classical football score models provide a statistical framework for estimating
match outcome probabilities. This project investigates whether the approach of
Dixon and Coles (1997) remains effective in contemporary European football,
beginning with the Premier League and subsequently extending to other leagues.
The intended outputs are a reproducible statistical investigation and an academic
paper in English.

The study is a contemporary evaluation inspired by *Modelling Association Football
Scores and Inefficiencies in the Football Betting Market* (Dixon & Coles, 1997),
not an exact replication of the original paper's historical experiments.

## Results at a glance

In the 2025/26 test season, unweighted Dixon-Coles had lower multiclass log loss
than independent Poisson in all five leagues. Time weighting lowered log loss
further in La Liga and Serie A. Each league’s figures use the same successful
fixtures for all three models. [Final test metrics](results/tables/multi_league_test_metrics.csv)

The pooled paired comparisons used the available fixture pairs for each model
comparison. Positive differences favor the candidate.

| Comparison | Paired matches | Mean log-loss improvement | 95% bootstrap CI |
| --- | ---: | ---: | ---: |
| Independent Poisson → Dixon-Coles | 1,710 | +0.001759 | [−0.000068, +0.003640] |
| Dixon-Coles → Time-weighted Dixon-Coles | 1,685 | +0.000045 | [−0.005585, +0.005790] |

Both intervals include zero, and neither pooled log-loss comparison reached
statistical significance after Holm adjustment.
[Pooled estimates](results/tables/statistical_inference_pooled.csv) ·
[Inference methods and limitations](docs/statistical_inference_results.md)

## Medium figures

The executed [visualization notebook](notebooks/06_medium_visualizations.ipynb)
generates three publication-ready, 300 DPI PNGs for *Is Dixon-Coles Still Better
Than Poisson? Testing a 1997 Football Model in 2026*.

| Figure | What it shows |
| --- | --- |
| [Low-score probabilities](results/figures/medium_01_low_score_probabilities.png) | Four exact-score forecasts for Arsenal–Liverpool on 8 January 2026. Both original models were reconstructed from strictly earlier matches and matched the archived 1X2 forecasts exactly. |
| [Model performance](results/figures/medium_02_model_performance.png) | Final 2025/26 log loss for three models across five leagues, with common-sample match counts. |
| [Statistical uncertainty](results/figures/medium_03_statistical_uncertainty.png) | The two pooled paired log-loss estimates and their existing 95% bootstrap intervals. |

## 2. Research Objectives

The investigation will address four questions:

- Does Dixon-Coles improve football score probability estimates compared with an independent Poisson model?
- Does temporal weighting improve predictive performance?
- How do model performance and assumptions vary across European leagues and seasons?
- Are the models well calibrated on unseen matches?

Comparisons with betting markets may form a secondary analysis; they are not the
primary research objective.

## 3. Dataset

The data source is [Football-Data.co.uk](https://www.football-data.co.uk/), which
provides historical football results and betting odds. Seven Excel files are
currently stored locally in `data/raw/`, covering seasons **2020/21–2026/27**.
The supplied data includes match dates, teams, final scores, and historical
betting odds. The first diagnostic audit is documented in
[`docs/data_audit_report.md`](docs/data_audit_report.md); it does not establish
external source accuracy or complete fixture coverage.

The **2026/27 season is ongoing** and will be treated separately from completed
seasons. Preparation currently covers E0, SP1, D1, I1, and F1. Rules, match counts,
and development/validation/test partitions are documented in
[`docs/data_preparation.md`](docs/data_preparation.md). Audit and preparation
results are reported separately from model evaluation.

## 4. Methodology and Current Scope

The initial Premier League comparison is implemented in
[`notebooks/03_statistical_models.ipynb`](notebooks/03_statistical_models.ipynb):
independent Poisson, unweighted Dixon-Coles and temporally weighted Dixon-Coles,
using the installed penaltyblog API. Models refit per match date using only
strictly earlier results, with an expanding training window. Same-date matches
never train each other's predictions.

Decay is selected by 2024/25 validation log loss from a predefined grid
`0, 0.0009, 0.0018, 0.0036, 0.005, 0.007` per day and frozen before loading
2025/26 test outcomes for the refinement. Task 06 added only the last two values.
The selected value is **0.005 per day** (half-life approximately **139 days**),
an interior value of this grid. The original Task 05 selection was 0.0036 per day.
All models use the same eligible histories and library-normalized score grids.
Log loss and RPS (H/D/A ordering) use common successful prediction cohorts:
**379/380 validation matches** and **375/380 test matches**. Every expected
fixture retains a local prediction row, including failure status and diagnostics.

Validation has one unavailable-team prediction per configuration. Test has one
unavailable-team prediction per configuration, plus one unweighted Dixon-Coles
nonconvergent fit affecting four fixtures. Predictions are not replaced. Aggregate
metrics and decay selection are in `results/tables/premier_league_*metrics.csv`
and `premier_league_decay_selection.csv`; match-level predictions remain local.
The validation cohort is common across all eight configurations (six weighted
decays and two baselines). Final test metrics use the intersection of the three
final configurations; baseline metrics are recalculated on that same cohort.

Task 05 aggregate tables and an archive checksum manifest are preserved in
`results/tables/task05/`; original prediction CSVs and the original modelling
manifest are preserved locally in `data/processed/task05_modelling/`. Original
Poisson and unweighted Dixon-Coles predictions are reused without changing their
values or failure records. `run_experiment` and `DECAY_GRID` retain the original
Task 05 procedure; `run_decay_refinement` and `REFINED_DECAY_GRID` implement Task 06.
The archive manifest identifies the original implementation commit for reproduction.

These Task 05–06 results describe E0. Small numerical differences do not
establish superiority or significance. The refined optimum is not at the upper
boundary, but the grid is small and failed fixtures limit complete-season
interpretation. The same test season has already been examined in Task 05; this
refinement is not an independent confirmatory study. Calibration, robustness
and betting-market analysis remain outside the completed evaluation.

Task 07 extends the identical procedure independently to SP1, D1, I1 and F1 in
[`notebooks/04_multi_league_evaluation.ipynb`](notebooks/04_multi_league_evaluation.ipynb).
Each new league selects from the same six-value decay grid using only 2024/25
validation log loss, then freezes its choice for 2025/26. League histories never
mix. Existing E0 results, its xi=0.005 selection and historical artifacts are
imported without refitting or retuning. Within-league comparisons use common
successful fixtures and explicit failure counts. The five-league tables and
limitations are in [`docs/multi_league_results.md`](docs/multi_league_results.md),
with two test-performance figures in `results/figures/`. That task reports no
pooled metric, inference, calibration study, or betting analysis.

Task 08 uses the existing frozen test predictions in
[`notebooks/05_statistical_inference.ipynb`](notebooks/05_statistical_inference.ipynb),
without refitting or regenerating predictions. Comparison A is Poisson versus
unweighted Dixon-Coles; B is unweighted versus weighted Dixon-Coles. Each uses
pairwise valid cases, with differences defined as baseline minus candidate loss.
The five-league pooled estimates weight each eligible match equally.

Inference uses 5,000 paired calendar-week bootstrap replications (Monday–Sunday,
within league), fixed base seed 20261113, percentile 95% intervals, and two-sided
null-centered bootstrap tests. Holm corrects the two pooled comparisons separately
for log loss and RPS. None rejects zero mean difference at 0.05 after correction;
all league-specific exploratory intervals also include zero. This does not prove
equivalence. Coverage, model failures (especially D1), approximate block dependence,
fixed-forecast uncertainty, and prior inspection of 2025/26 limit interpretation.
Full results and assumptions are in
[`docs/statistical_inference_results.md`](docs/statistical_inference_results.md).
No additional modelling or manuscript writing was undertaken.

## 5. Technology Stack

The project uses Python 3.12 (initial environment: **3.12.12**) and Jupyter for
notebook-based research. pandas, NumPy, SciPy, and openpyxl support data handling
and numerical computation; penaltyblog and scikit-learn support modelling and
evaluation; matplotlib and seaborn support visualization; pytest supports testing.

Direct dependency versions are pinned in `pyproject.toml`. The exact installed
versions, including transitive dependencies and build tools, are recorded in
`requirements.lock.txt`.

## 6. Project Structure

The current structure is shown below, omitting Git internals, caches, and generated
package metadata. Raw datasets are stored locally; the original paper PDF is
included in `docs/` as a research reference.

```text
.
├── .venv/                         # Local Python environment
├── .vscode/
│   ├── extensions.json
│   └── settings.json
├── data/
│   ├── raw/
│   │   ├── .gitkeep
│   │   ├── all-euro-data-2020-2021.xlsx
│   │   ├── all-euro-data-2021-2022.xlsx
│   │   ├── all-euro-data-2022-2023.xlsx
│   │   ├── all-euro-data-2023-2024.xlsx
│   │   ├── all-euro-data-2024-2025.xlsx
│   │   ├── all-euro-data-2025-2026.xlsx
│   │   └── all-euro-data-2026-2027.xlsx
│   └── processed/                # Local, Git-ignored outputs
│       ├── .gitkeep
│       ├── audit_diagnostics.json
│       ├── matches_all.csv
│       ├── matches_development.csv
│       ├── matches_validation.csv
│       ├── matches_test.csv
│       ├── matches_ongoing_2026_27.csv
│       ├── preparation_manifest.json
│       ├── modelling_manifest.json
│       ├── task05_modelling/       # Local historical prediction snapshots
│       ├── multi_league_validation_predictions.csv
│       ├── multi_league_manifest.json
│       └── inference_manifest.json
├── docs/
│   ├── .gitkeep
│   ├── data_audit_report.md
│   ├── data_preparation.md
│   ├── multi_league_results.md
│   ├── statistical_inference_results.md
│   └── Modelling Association Football Scores and Inefficiencies in the Football Betting Market.pdf
├── notebooks/
│   ├── .gitkeep
│   ├── 01_data_audit.ipynb
│   ├── 02_data_preparation.ipynb
│   ├── 03_statistical_models.ipynb
│   ├── 04_multi_league_evaluation.ipynb
│   ├── 05_statistical_inference.ipynb
│   └── 06_medium_visualizations.ipynb
├── paper/
│   └── .gitkeep
├── results/
│   ├── figures/
│   │   ├── .gitkeep
│   │   ├── multi_league_log_loss.png
│   │   ├── multi_league_rps.png
│   │   ├── log_loss_differences_ci.png
│   │   ├── medium_01_low_score_probabilities.png
│   │   ├── medium_02_model_performance.png
│   │   ├── medium_03_statistical_uncertainty.png
│   │   └── rps_differences_ci.png
│   └── tables/
│       ├── .gitkeep
│       ├── data_inventory.csv
│       ├── data_quality_summary.csv
│       ├── duplicate_report.csv
│       ├── team_consistency_report.csv
│       ├── odds_coverage.csv
│       ├── premier_league_validation_predictions.csv  # Local
│       ├── premier_league_validation_metrics.csv
│       ├── premier_league_decay_selection.csv
│       ├── premier_league_test_predictions.csv        # Local
│       ├── premier_league_test_metrics.csv
│       ├── task05/                # Historical aggregate tables and archive manifest
│       ├── multi_league_decay_selection.csv
│       ├── multi_league_validation_metrics.csv
│       ├── multi_league_test_metrics.csv
│       ├── multi_league_test_predictions.csv         # Local
│       ├── statistical_inference_by_league.csv
│       ├── statistical_inference_pooled.csv
│       └── prediction_coverage.csv
├── src/
│   └── dixon_coles_modern/
│       ├── __init__.py
│       ├── audit.py
│       ├── prepare.py
│       ├── models.py
│       ├── evaluation.py
│       └── inference.py
├── tests/
│   ├── test_environment.py
│   ├── test_audit.py
│   ├── test_prepare.py
│   ├── test_models.py
│   ├── test_evaluation.py
│   ├── test_multi_league.py
│   └── test_inference.py
├── .gitignore
├── .python-version
├── README.md
├── pyproject.toml
└── requirements.lock.txt
```

## 7. Getting Started

Run commands from the project root on macOS/Linux. To use the existing environment:

```bash
source .venv/bin/activate
```

For a fresh checkout, first create the environment using Python 3.12.12:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install the recorded dependencies and the local package:

```bash
python -m pip install -r requirements.lock.txt
python -m pip install --no-deps --no-build-isolation -e .
```

In VS Code, open the project folder and install the recommended Python and Jupyter
extensions. Use **Python: Select Interpreter** to choose `.venv/bin/python`.
When opening a notebook, use its kernel picker to select **Python Environments**
and the same interpreter. Run all cells in `notebooks/01_data_audit.ipynb` to
regenerate the diagnostic audit tables and report. Execution works from the root
or `notebooks/`; all seven raw workbooks are required. Row-level diagnostic
pointers are written locally to Git-ignored `data/processed/audit_diagnostics.json`;
the audit creates no processed match dataset.

Run all cells in `notebooks/02_data_preparation.ipynb` to prepare the five selected
leagues and regenerate the five match CSVs and local provenance manifest. All
outputs in `data/processed/` stay excluded from Git. Development covers
2020/21–2023/24, validation 2024/25, and test 2025/26; ongoing 2026/27 stays separate.
Preparation preserves source team names and includes completed, valid matches only.

Run `notebooks/03_statistical_models.ipynb` to rerun the E0 expanding-window
comparison with the Task 06 refinement. It verifies the Task 05 archive, loads
the prepared development/validation partitions, evaluates the two new decays,
freezes the validation-selected decay, then loads test outcomes and evaluates
only the selected weighted configuration. Archived baseline predictions are reused. Runtime depends on the
number of date-wise fits. Local predictions and `modelling_manifest.json` retain
coverage, failures, historical-training signatures and source-file hashes.

Run `notebooks/04_multi_league_evaluation.ipynb` for the four new league evaluations
and the existing E0 reference. It checks E0/source hashes, saves aggregate tables,
local test predictions, the two figures, and the multi-league report. Existing
E0 prediction files from Task 06 are required; the multi-league runner does not
recreate or overwrite them.

Run `notebooks/05_statistical_inference.ipynb` for paired block-bootstrap inference
on the already saved final forecasts. Both the multi-league and Task 06 E0 test
prediction files are required; E0 overlap is verified and included once. Missing
files cause an error rather than prediction reconstruction. The notebook writes
three aggregate CSVs, two interval figures, the report and a local integrity manifest.

Run [notebook 06](notebooks/06_medium_visualizations.ipynb) to regenerate the
three Medium PNGs. It requires the prepared development, validation and test
partitions, both local final prediction CSVs, and the versioned multi-league
metrics and pooled inference CSVs. It verifies the reconstructed fixture against
the archived prediction and checks the research files’ hashes after export.

The existing environment also has a kernel named **Python (dixon-coles-modern)**.
To recreate this optional environment-local registration after rebuilding `.venv`:

```bash
python -m ipykernel install --sys-prefix --name dixon-coles-modern --display-name "Python (dixon-coles-modern)"
```

Run all environment, data, model integration, and metric tests:

```bash
python -m pytest
```

Alternatively, start JupyterLab with `python -m jupyterlab`. Use `deactivate` to
leave the environment. All installations should remain inside `.venv`.

## 8. Research Progress

- [x] Project initialization
- [x] Raw data collected
- [x] Original paper added to local documentation
- [x] Data quality audit
- [x] Data preparation
- [ ] Exploratory data analysis
- [x] Statistical modelling — five-league comparison, including E0 decay refinement
- [x] Model evaluation — five-league log loss and RPS; calibration remains planned
- [x] Statistical inference — paired calendar-week bootstrap
- [x] Publication figures — three Medium PNGs and an executed visualization notebook
- [ ] Robustness analysis
- [ ] Scientific manuscript

Collection indicates local file availability, not validated data quality or
complete coverage of the ongoing season. Model evaluation covers five leagues,
with explicit failure accounting. Initial paired inference is complete under
the documented bootstrap assumptions; no evidence of improvement remains after
the specified pooled Holm correction. This is not proof of equivalence or a
general conclusion about classical models.

## 9. References

Dixon, M. J., & Coles, S. G. (1997). *Modelling Association Football Scores and
Inefficiencies in the Football Betting Market*. Journal of the Royal Statistical
Society: Series C (Applied Statistics), 46(2), 265–280.

Football-Data.co.uk. *Historical football results and betting odds*.
[Data source](https://www.football-data.co.uk/data.php).

## 10. Data Availability and Reproducibility

Raw Excel datasets in `data/raw/` are stored locally and are not intended for
redistribution through this repository. Obtain datasets from the source provider
and place them in the documented local directory. The original paper PDF is
included in `docs/` as a research reference. No licensing or redistribution
permissions are asserted here.

The repository records the Python version, dependency versions, package structure,
and environment smoke tests. The dependency lock captures the initial environment;
other operating systems or architectures may require a different resolution.
Preparation procedures and counts are documented in `docs/data_preparation.md`;
source provenance and hashes are retained in the local prepared datasets and
manifest. The executed modelling notebook documents the initial E0 evaluation;
its match-level prediction CSVs are excluded from Git. Aggregate metrics are
versioned. Initial paired inference is documented separately; further robustness
analysis, calibration and paper preparation remain incomplete.

## Study 3 planning

[Task 14 competition calendars and coverage audit](docs/study3_calendar.md)
