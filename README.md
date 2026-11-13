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

## 4. Methodology — Planned

The planned comparison comprises an independent Poisson model, a Dixon-Coles
model, and a temporally weighted Dixon-Coles model. Chronological validation will
be used to assess predictions on unseen matches. Planned evaluation includes
probability calibration, log loss, ranked probability score, and statistical
uncertainty around performance estimates and comparisons.

These methods have not yet been implemented or evaluated. Detailed modelling,
validation, and uncertainty estimation procedures remain to be established.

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
│       └── preparation_manifest.json
├── docs/
│   ├── .gitkeep
│   ├── data_audit_report.md
│   ├── data_preparation.md
│   └── Modelling Association Football Scores and Inefficiencies in the Football Betting Market.pdf
├── notebooks/
│   ├── .gitkeep
│   ├── 01_data_audit.ipynb
│   └── 02_data_preparation.ipynb
├── paper/
│   └── .gitkeep
├── results/
│   ├── figures/
│   │   └── .gitkeep
│   └── tables/
│       ├── .gitkeep
│       ├── data_inventory.csv
│       ├── data_quality_summary.csv
│       ├── duplicate_report.csv
│       ├── team_consistency_report.csv
│       └── odds_coverage.csv
├── src/
│   └── dixon_coles_modern/
│       ├── __init__.py
│       ├── audit.py
│       └── prepare.py
├── tests/
│   ├── test_environment.py
│   ├── test_audit.py
│   └── test_prepare.py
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

The existing environment also has a kernel named **Python (dixon-coles-modern)**.
To recreate this optional environment-local registration after rebuilding `.venv`:

```bash
python -m ipykernel install --sys-prefix --name dixon-coles-modern --display-name "Python (dixon-coles-modern)"
```

Run the environment, audit, and preparation tests:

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
- [ ] Statistical modelling
- [ ] Model evaluation
- [ ] Robustness analysis
- [ ] Scientific manuscript

Collection indicates local file availability, not validated data quality or
complete coverage of the ongoing season. The audit is diagnostic only; no
football-performance analysis, modelling, or model evaluation is complete.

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
manifest. Analysis reproduction instructions will be added as those stages are
developed. No complete analysis workflow is available yet.
