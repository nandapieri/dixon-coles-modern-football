# Task 25 — Men's and women's comparative analysis

## Scope and comparison basis

This is a descriptive archive comparison. It combines the 19 unique men's international competitions archived under Study 3 with 11 distinct European reference competitions. The 11 are identified by competition codes (`E0`, `SP1`, `D1`, `I1`, `F1`, `SP2`, `I2`, `P1`, `E2`, `N1`, `D2`), so Study 1 results are not added a second time. Women's results come from the frozen Task 24 output. No women's model was refitted and no test-period results were used to select features, models, or parameters.

The scoring profiles use the archived men's pretest files and Study 4 development plus validation features. The men's archives are not one uniform experiment: the 19 international evaluations use the Study 3 protocol, while the 11 European results are older archived evaluations. Test periods, available history, selected grid/selection procedures, and prediction handling may differ. Accordingly, the cross-gender contrasts below are descriptive, not causal or protocol-matched.

## Pooled archived results

Gain is baseline loss minus candidate loss, so positive values favor the candidate. A is Poisson versus Dixon-Coles; B is Dixon-Coles versus temporally weighted Dixon-Coles. RPS is secondary. Match-weighted results weight every paired fixture equally; equal-competition results average the competition-specific gains.

| Group | Pair | Metric | Competitions | Paired matches | Match-weighted gain | Equal-competition gain |
|---|---:|---|---:|---:|---:|---:|
| Women | A | Log loss | 8 | 988 | 0.01364 | 0.01528 |
| Women | A | RPS | 8 | 988 | 0.00116 | 0.00135 |
| Women | B | Log loss | 8 | 974 | 0.05486 | 0.05151 |
| Women | B | RPS | 8 | 974 | 0.01640 | 0.01565 |
| Men | A | Log loss | 30 | 9,139 | 0.00116 | 0.00124 |
| Men | A | RPS | 30 | 9,139 | 0.00009 | 0.00009 |
| Men | B | Log loss | 30 | 9,111 | 0.00623 | 0.00583 |
| Men | B | RPS | 30 | 9,111 | 0.00218 | 0.00194 |

The archived women's gains are larger on these summaries, particularly for B. This difference should not be read as a gender effect: the archives do not share matched seasons, and the men's group contains 30 competitions with substantially larger paired samples and mixed evaluation vintages.

For women, the A three-model common sample contains 974 fixtures (versus 988 for pairwise A): its match-weighted gain is 0.01405 log loss and 0.00119 RPS. B is unchanged at 974 fixtures because its pairwise set is already the common-three set. Relative gains and per-competition rho medians are retained in `competition_model_comparison.csv`.

## Women's competition diagnostics

The gain distribution is uneven. NWSL contributes about 72% of net match-weighted A log-loss gain and 85% of A RPS gain. Under B, Sweden contributes about 44% of net log-loss gain and 37% of RPS gain; Spain contributes about 28% and 34%, respectively; Norway contributes about 24% and 27%. Contributions are shares of the net sum, so negative contributions can appear and the shares need not represent a causal attribution.

All women's leave-one-competition-out match-weighted gains remain positive in the archived pairwise samples: A log loss ranges from 0.00434 to 0.01787; A RPS from 0.00020 to 0.00151; B log loss from 0.03689 to 0.06199; and B RPS from 0.01243 to 0.01853. These are descriptive sensitivity checks, not inference.

At fixture level, B loss gains are dispersed. Norway has a mean gain of 0.219 but standard deviation 0.490, with a minimum of −1.333. Sweden's mean is 0.142, standard deviation 0.593, and maximum 2.688. Several of the largest gains are Sweden fixtures involving the same provider-coded club (`SWE:provider:100011075`); a targeted identity check found no alias or collision in the frozen mapping. In the 2025 test data, this is Rosengård W, and the same team correctly appears in 22 different paired fixtures. Those 22 fixtures account for 24.3% of Sweden's net A LL gain, 13.3% of A RPS, 70.7% of B LL, and 61.7% of B RPS. Fourteen Swedish fixtures are in the top-20 absolute B fixture differences across competitions; seven involve Rosengård. These are distinct scheduled fixtures involving recurring teams, not duplicate match rows. The model pipeline maps source names to canonical IDs before fitting and prediction, and the prediction records preserve those same IDs. The extreme fixtures are listed without changing their predictions. NWSL A has a large average paired gain (0.086 log loss), while its weighted model is identical to unweighted Dixon-Coles at selected decay zero. The same zero-decay equivalence applies to WSL, making B exactly zero in both.

For interpretation of the concentration, existing match-weighted leave-one-competition-out gains are: omit NWSL — A LL/RPS 0.00434/0.00020, B 0.06199/0.01853; omit Damallsvenskan — A 0.01358/0.00129, B 0.03689/0.01243; omit Toppserien — A 0.01390/0.00119, B 0.04450/0.01280. All remain positive. The targeted identity tables are `sweden_B_extreme_fixtures_identity_check.csv` and `sweden_rosengard_gain_contribution.csv` in the comparative audit tables.

Norway and Sweden selected the upper frozen decay grid value, ξ = 0.007. Their validation weighted log loss declined across the available grid: Norway 0.885 at ξ=0 to 0.648 at ξ=0.007; Sweden 0.792 to 0.757. The associated RPS also declined. This is a boundary selection, not evidence that the unconstrained optimum lies at that value. Norway's candidate has five failed prediction fits on the validation selection sample and Sweden's top-grid setting has one; all decay rows and their scored counts are preserved in the table artifact.

## Coverage and failure diagnostics

Task 24 test coverage was 1,137/1,148 (99.0%) for Poisson, 988/1,148 (86.1%) for unweighted Dixon-Coles, and 1,022/1,148 (89.0%) for weighted Dixon-Coles. Pairwise A used 988 fixtures and B used 974; three-model common-sample summaries are separately archived. Across competitions, particularly low coverage affects NWSL (61.5% A pair coverage), Norway (70.0%), and A-League Women (82.9%); the frozen failure records also contain fit failures, unseen teams, and invalid probabilities. Fit failures are dominated by optimizer iteration-limit errors. Some absent outputs are therefore not random missingness, and comparisons condition on each model pair's common available fixtures.

There are five test invalid-probability prediction records (and 21 in validation). The recorded error text says the goal matrix contained negative probabilities. The persisted failure records do not include the full matrix values, so the exact cells and magnitude cannot be recovered from this archive without rerunning the model. Predictions were not modified. The 11 unique unseen-team fixture records and all failure rows are retained in the generated tables.

## Matched men's/women's feasibility

The frozen comparative design permitted matched men's evaluations only where equivalent calendar windows and the approved evaluation procedure could be supported by existing data. Men's archives have plausible jurisdictional analogues for England, Germany, Spain, France, Italy, Norway, Netherlands (not one of the selected women's competitions), Australia, Brazil, and the USA (archive IDs where present). However, the available archived men's predictions do not verify the same calendar windows and do not consistently use the Study 4 validation selection and execution path. Sweden has no Damallsvenskan men's analogue. No matched men's refit was executed because the required existing-data equivalence was not established and Task 25 prohibits unsupported refitting. The feasibility matrix records each selected women's competition.

## Task 26 handover

Before interpreting or extending the comparison, Task 26 should:

1. Keep the descriptive archive comparison separate from any matched design.
2. Resolve whether an approved, equivalent male evaluation can be assembled for jurisdictional analogues using existing source histories and comparable calendar windows; if not, retain the feasibility result and do not describe the pooled differences as gender differences.
3. Audit the large women's B fixture gains, especially repeated Sweden provider-coded team fixtures and Norway's high-variance paired differences, while preserving Task 24 predictions.
4. Document the missing raw goal matrices for invalid-probability failures and treat model coverage as an outcome of the pipeline.

## Reproducibility artifacts

`scripts/mens_womens_analysis.py` builds tables under `results/tables/mens_womens_comparative_analysis/`. Figures are under `results/figures/mens_womens_comparative_analysis/`. The notebook `notebooks/20_mens_womens_comparative_analysis.ipynb` runs the deterministic archive summarization. Source result files are read-only inputs to this task.
