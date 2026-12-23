# Dixon-Coles in Modern Football: A Contemporary Statistical Evaluation

## 1. Project Overview

This project evaluates independent Poisson, Dixon-Coles and time-weighted
Dixon-Coles forecasts of home wins, draws and away wins. It asks whether the
models improve out-of-sample predictions and whether league characteristics
help explain the size of those gains.

| Study | Scope | Results |
| --- | --- | --- |
| 1 | Five major European leagues | [Model evaluation](docs/multi_league_results.md) · [Inference](docs/statistical_inference_results.md) |
| 2 | Expanded European sample of 11 competitions in seven countries | [Cross-league analysis](docs/european_cross_league_analysis.md) · [Inference](docs/european_statistical_inference.md) |
| 3 | External validation in 19 previously unexamined competitions across 16 jurisdictions | [Findings](docs/study3_final_scientific_findings.md) · [Executed notebook](notebooks/16_international_statistical_inference.ipynb) |
| 4 | Women's football evaluation in eight domestic competitions | [Final findings](docs/study4_final_scientific_findings.md) · [Inference](docs/womens_football_statistical_inference.md) · [Publication handover](docs/study4_publication_handover.md) |

## Results at a glance

### Study 3 · International external validation

**Temporal weighting produced the most robust improvement.** It reduced mean
test log loss by 0.812% relative to unweighted Dixon-Coles. The correction alone
reduced log loss by 0.107% relative to independent Poisson. Both comparisons
improved log loss in 15 of 19 competitions.

| Comparison | Paired matches | Mean log-loss gain | Pointwise 95% bootstrap CI | Holm p |
| --- | ---: | ---: | ---: | ---: |
| Independent Poisson → Dixon-Coles | 5,127 | +0.001117 | [+0.000236, +0.002058] | 0.0166 |
| Dixon-Coles → Time-weighted Dixon-Coles | 5,124 | +0.008462 | [+0.004667, +0.012284] | 0.0002 |

These estimates weight each successfully paired match equally. The primary
bootstrap resampled calendar weeks independently within competitions. When
weeks were resampled jointly across leagues, the interval for the correction
included zero. The interval for temporal weighting remained positive.

[Performance and RPS](docs/international_statistical_inference.md) ·
[Sensitivity results](docs/study3_sensitivity_results.md) ·
[Tables](results/tables/international_statistical_inference/) ·
[Figures](results/figures/international_statistical_inference/)

### Studies 2 and 3 · What explains the gains?

The pre-test frequency of 0–0, 1–0, 0–1 and 1–1 had a Pearson correlation
with the correction’s log-loss gain of −0.184 in Europe and +0.001 internationally.
The international 95% competition-pairs interval [−0.509, +0.468] leaves
substantial associations in either direction plausible. The five secondary
associations also remained uncertain after multiplicity adjustment.
[External validation assessment](docs/study3_external_validation.md)

### Study 4 · Women's football

Across eight competitions, the primary paired estimates favored both Dixon-Coles
over independent Poisson and temporal weighting over unweighted Dixon-Coles.
The inference report gives log-loss and RPS estimates, bootstrap intervals,
multiplicity-adjusted tests, coverage diagnostics and sensitivity analyses.
Results are descriptive: prediction coverage varies by competition, some
post-hoc exclusions attenuate the weighted-model gain, and men's/women's
differences do not identify causal gender effects.
[Final findings](docs/study4_final_scientific_findings.md) ·
[Tables](results/tables/womens_football_statistical_inference/) ·
[Figures](results/figures/womens_football_statistical_inference/) ·
[Executed notebook](notebooks/21_womens_football_statistical_inference.ipynb)

### Study 1 · Initial five-league evaluation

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

### Study 1 · Medium figures

The executed [visualization notebook](notebooks/06_medium_visualizations.ipynb)
generates three publication-ready, 300 DPI PNGs for *Is Dixon-Coles Still Better
Than Poisson? Testing a 1997 Football Model in 2026*.

| Figure | What it shows |
| --- | --- |
| [Low-score probabilities](results/figures/medium_01_low_score_probabilities.png) | Four exact-score forecasts for Arsenal–Liverpool on 8 January 2026. Both original models were reconstructed from strictly earlier matches and matched the archived 1X2 forecasts exactly. |
| [Model performance](results/figures/medium_02_model_performance.png) | Final 2025/26 log loss for three models across five leagues, with common-sample match counts. |
| [Statistical uncertainty](results/figures/medium_03_statistical_uncertainty.png) | The two pooled paired log-loss estimates and their existing 95% bootstrap intervals. |

## 2. Research Objectives

The investigation addresses four questions:

- Does Dixon-Coles improve football score probability estimates compared with an independent Poisson model?
- Does temporal weighting improve predictive performance?
- How do model performance and assumptions vary across competitions and seasons?
- Are the models well calibrated on unseen matches? (Planned)

Comparisons with betting markets may form a secondary analysis; they are not the
primary research objective.

## 3. Dataset

The initial European audit used seven [Football-Data.co.uk](https://www.football-data.co.uk/)
workbooks covering 2020/21–2026/27. The ongoing 2026/27 season was kept separate
at the snapshot date. See the [audit](docs/data_audit_report.md), [five-league
preparation](docs/data_preparation.md) and [extended evaluation](docs/extended_model_evaluation.md).

Study 3 used the 15 December 2026 snapshot. The [source register](docs/international_data_sources.md)
covers Football-Data, eatpizzanot, OpenFootball and Kaggle. The [international audit](docs/international_data_audit_expansion.md)
and [selection report](docs/international_candidate_selection.md) document coverage,
competition formats and verification limits. Independent fixture verification
was partial. Neutral venue status remains unknown.

## 4. Methodology and Current Scope

### International design

Under [protocol 1.0.0](docs/study3_research_protocol.md), each competition
contributed four development cycles, one validation cycle and one test cycle
aligned to its calendar. The primary sample contained 20,153 development,
5,165 validation and 5,215 test matches. Decay was selected on each competition’s
common validation sample before test evaluation. Argentina was previously
examined and remains supplementary. The protocol was frozen internally.

[International model evaluation](docs/international_model_evaluation.md) ·
[Cross-continental analysis](docs/international_cross_league_analysis.md) ·
[Statistical plan](docs/study3_statistical_analysis_plan.md)

### Study 1 implementation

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

## 5. Technology Stack

The project uses Python 3.12 (initial environment: **3.12.12**) and Jupyter for
notebook-based research. pandas, NumPy, SciPy, and openpyxl support data handling
and numerical computation; penaltyblog and scikit-learn support modelling and
evaluation; matplotlib and seaborn support visualization; pytest supports testing.

Direct dependency versions are pinned in `pyproject.toml`. The exact installed
versions, including transitive dependencies and build tools, are recorded in
`requirements.lock.txt`.

## 6. Project Structure

| Path | Contents |
| --- | --- |
| [config](config/) | Frozen Study 3 configuration |
| [docs](docs/) | Protocols, source registers, study reports and execution logs |
| [notebooks](notebooks/) | Executed analyses from data audit through international inference |
| [src/dixon_coles_modern](src/dixon_coles_modern/) | Model adapters, metrics and statistical routines |
| [scripts](scripts/) | Data audits, protocol validation, evaluation and inference workflows |
| [tests](tests/) | Automated checks |
| [results/tables](results/tables/) and [results/figures](results/figures/) | Versioned summaries and graphics |
| `data/raw/` and `data/processed/` | Local source files, processed matches and checkpoints |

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

### Reproducing the studies

A fresh checkout supports reading the executed notebooks and aggregate results.
Full execution and data-dependent tests require local inputs. Keep the approved
snapshot and archived forecasts intact when replaying the studies.

- **Study 3** — Follow the [evaluation log](docs/study3_execution_log.md) and
  [inference runbook](docs/study3_inference_execution_log.md) for prerequisites,
  validation, checkpoint recovery and independent table reproduction.
- **Study 2** — See [European inference](notebooks/10_european_statistical_inference.ipynb)
  and its [protocol](docs/study_2_inference_protocol.md).
- **Study 1** — The steps below cover notebooks 01–06.

### Study 1 notebook workflow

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

- [x] Study 1 — Five-league evaluation, paired inference and publication figures
- [x] Study 2 — European scoring profiles, extended evaluation and inference
- [x] Study 3 — International audit, frozen protocol, evaluation and external validation
- [x] Task 19 — All feasible sensitivity analyses and [publication handover](docs/study3_publication_handover.md)
- [x] Study 4 — Women's football audit, protocol, evaluation, comparative analysis and statistical inference
- [ ] Task 20 — Scientific manuscript

Of 29 registered sensitivity entries, 27 ran in full. The competitions shared
no common test-date window. The regular-stage variant ran for Ecuador and
K League 1, but removing final groups disconnected China’s 2021 schedule.

## 9. References

Dixon, M. J., & Coles, S. G. (1997). *Modelling Association Football Scores and
Inefficiencies in the Football Betting Market*. Journal of the Royal Statistical
Society: Series C (Applied Statistics), 46(2), 265–280.

Football-Data.co.uk. *Historical football results and betting odds*.
[Data source](https://www.football-data.co.uk/data.php).

## 10. Data Availability and Reproducibility

Raw datasets, processed matches, fit caches and fixture-level prediction archives
are kept locally. Consult the [international download manifest](results/tables/international_data_audit/download_manifest.csv)
for provenance and provider terms. Source availability and redistribution rights
vary. The original paper PDF is included in `docs/` as a research reference.

Task 19 reproduced all 34 statistical CSVs byte for byte from the sealed forecasts
using independent statistical caches. The [publication manifest](results/tables/international_statistical_inference/publication_input_manifest.csv)
records the input manifest and output hashes. See the [execution log](docs/study3_inference_execution_log.md)
for the tested environment, local prerequisites and limitations.
