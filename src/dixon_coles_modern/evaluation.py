"""Outcome scoring in the fixed order home win, draw, away win (H, D, A)."""
from __future__ import annotations

import numpy as np
import pandas as pd

OUTCOMES = ('H', 'D', 'A')
PROBABILITY_COLUMNS = ('p_home', 'p_draw', 'p_away')


def check_probabilities(probabilities) -> np.ndarray:
    values = np.asarray(probabilities, dtype=float)
    if values.ndim != 2 or values.shape[1] != 3 or not len(values):
        raise ValueError('Expected a nonempty n-by-3 probability array ordered H/D/A')
    if not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError('Probabilities must be finite and between zero and one')
    if not np.allclose(values.sum(axis=1), 1, atol=1e-10, rtol=0):
        raise ValueError('Outcome probabilities must sum to one')
    return values


def outcome_indices(outcomes) -> np.ndarray:
    values = np.asarray(outcomes)
    if values.ndim != 1 or not np.isin(values, OUTCOMES).all():
        raise ValueError('Outcomes must be a vector of H, D, A labels')
    return np.array([OUTCOMES.index(value) for value in values], dtype=int)


def score_inputs(outcomes, probabilities):
    probabilities = check_probabilities(probabilities)
    labels = outcome_indices(outcomes)
    if len(labels) != len(probabilities):
        raise ValueError('Outcome and probability lengths differ')
    return labels, probabilities


def log_loss(outcomes, probabilities) -> float:
    """Mean negative natural log of the observed outcome probability; no clipping.

    An observed outcome assigned exactly zero probability yields positive infinity.
    """
    labels, probabilities = score_inputs(outcomes, probabilities)
    with np.errstate(divide='ignore'):
        return float(-np.log(probabilities[np.arange(len(labels)), labels]).mean())


def ranked_probability_score(outcomes, probabilities) -> float:
    """Mean RPS = 1/(K-1) sum(k=1..K-1) (cumulative p - cumulative y)^2."""
    labels, probabilities = score_inputs(outcomes, probabilities)
    observed = np.eye(3)[labels]
    differences = np.cumsum(probabilities, axis=1)[:, :2] - np.cumsum(observed, axis=1)[:, :2]
    return float(np.mean(np.sum(differences ** 2, axis=1) / 2))


def evaluation_summary(predictions: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Score every configuration on the same jointly successful fixture cohort.

    Failure rows remain in prediction output. No failed probability is imputed.
    IDs must be complete, unique per configuration, and identical across configs.
    """
    if predictions.empty:
        raise ValueError('No prediction records')
    if predictions.duplicated(['configuration', 'match_id']).any():
        raise ValueError('Duplicate prediction keys')
    groups = list(predictions.groupby('configuration', sort=False))
    expected = set(groups[0][1].match_id)
    common = expected.copy()
    observed = {}
    for _, group in groups:
        if set(group.match_id) != expected:
            raise ValueError('Configurations do not cover identical fixtures')
        good = group.status.eq('ok')
        if good.any():
            check_probabilities(group.loc[good, list(PROBABILITY_COLUMNS)])
        common &= set(group.loc[good, 'match_id'])
        for row in group.itertuples():
            if row.match_id in observed and observed[row.match_id] != row.observed_outcome:
                raise ValueError('Inconsistent observed outcomes across configurations')
            observed[row.match_id] = row.observed_outcome
    common_ids = sorted(common)
    if not common_ids:
        raise ValueError('No jointly successful predictions to compare')
    rows = []
    for name, group in groups:
        scored = group.set_index('match_id').loc[common_ids]
        probabilities = scored.loc[:, list(PROBABILITY_COLUMNS)]
        row = dict(configuration=name, model=group.model.iloc[0], decay_xi=group.decay_xi.iloc[0],
            n_expected=len(group), n_predicted=int(group.status.eq('ok').sum()),
            n_scored=len(scored), n_not_scored=len(group)-len(scored),
            n_failed=int(group.status.ne('ok').sum()),
            fit_failure_rows=int(group.status.eq('fit_failed').sum()),
            fit_failure_dates=group.loc[group.status.eq('fit_failed'), 'date'].nunique(),
            prediction_failure_rows=int(group.status.eq('prediction_failed').sum()),
            log_loss=log_loss(scored.observed_outcome, probabilities),
            rps=ranked_probability_score(scored.observed_outcome, probabilities))
        for outcome, column in zip(OUTCOMES, PROBABILITY_COLUMNS):
            row[f'mean_{column}'] = float(probabilities[column].mean())
            row[f'observed_{outcome.lower()}_frequency'] = float(scored.observed_outcome.eq(outcome).mean())
        rows.append(row)
    return pd.DataFrame(rows), common_ids


def select_decay(validation_metrics: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    """Validation log loss only; exact ties choose the smaller decay, never test scores."""
    candidates = validation_metrics[validation_metrics.model.eq('dixon_coles_weighted')].copy()
    if candidates.empty or not np.isfinite(candidates.log_loss).all():
        raise ValueError('No finite validation log-loss comparison for decay selection')
    if candidates.n_scored.nunique() != 1:
        raise ValueError('Decay candidates must use a common validation cohort')
    candidates = candidates.sort_values(['log_loss', 'decay_xi'], kind='stable').reset_index(drop=True)
    selected = float(candidates.decay_xi.iloc[0])
    candidates['selected'] = candidates.decay_xi.eq(selected)
    candidates['selection_partition'] = 'validation_2024_25'
    candidates['selection_metric'] = 'log_loss'
    return selected, candidates


def write_multi_league_results(root, results: dict) -> None:
    """Two descriptive figures and an aggregate report; no pooled metric or inference."""
    from pathlib import Path
    import matplotlib
    matplotlib.use('Agg')  # File artifacts also work outside a notebook/GUI session.
    import matplotlib.pyplot as plt
    from .audit import markdown_table

    root = Path(root)
    order = ['E0', 'SP1', 'D1', 'I1', 'F1']
    names = {'poisson': 'Poisson', 'dixon_coles': 'Dixon-Coles',
             'dixon_coles_weighted': 'Weighted Dixon-Coles'}
    test = results['multi_league_test_metrics']
    validation = results['multi_league_validation_metrics']
    selection = results['multi_league_decay_selection']
    chosen = selection[selection.selected].copy()
    selected_validation = validation[validation.apply(
        lambda row: row.model != 'dixon_coles_weighted' or
        np.isclose(row.decay_xi, results['selected_xi'][row.league], rtol=0, atol=1e-14), axis=1)]
    figures = root / 'results/figures'
    figures.mkdir(parents=True, exist_ok=True)
    for metric, label in [('log_loss', 'Multiclass log loss'), ('rps', 'Ranked Probability Score')]:
        fig, ax = plt.subplots(figsize=(9, 4.8))
        positions = np.arange(len(order))
        for number, (model, display_name) in enumerate(names.items()):
            subset = test[test.model.eq(model)].set_index('league').reindex(order)
            ax.bar(positions + (number - 1) * .25, subset[metric], width=.24, label=display_name)
        ax.set_xticks(positions, order)
        ax.set_ylim(bottom=0)
        ax.set_ylabel(label + ' (lower is better)')
        ax.set_title('2025/26 test: common successful matches within each league')
        ax.legend(frameon=False, fontsize=9, loc='upper center',
                  bbox_to_anchor=(.5, -.12), ncol=3)
        ax.spines[['top', 'right']].set_visible(False)
        fig.tight_layout()
        fig.savefig(figures / f'multi_league_{metric}.png', dpi=180,
                    metadata={'Software': 'Matplotlib'})
        plt.close(fig)
    comparison = test[['league', 'model', 'decay_xi', 'n_expected', 'n_predicted', 'n_scored',
                       'n_not_scored', 'n_failed', 'fit_failure_dates', 'fit_failure_rows',
                       'log_loss', 'rps']].copy()
    for table in (comparison, chosen, selected_validation):
        for column in ('log_loss', 'rps'):
            table[column] = table[column].round(6)
    chosen['half_life_days'] = chosen.half_life_days.round(1)
    failed = []
    for phase, predictions in [('validation', results['validation_predictions']),
                               ('test', results['multi_league_test_predictions'])]:
        group = predictions[predictions.status.ne('ok')].groupby(
            ['league', 'status', 'error'], dropna=False).size().reset_index(name='configuration_match_rows')
        group.insert(0, 'phase', phase)
        failed.append(group)
    failures = pd.concat(failed, ignore_index=True)
    weighted = test[test.model.eq('dixon_coles_weighted')].set_index('league')
    poisson = test[test.model.eq('poisson')].set_index('league')
    dc = test[test.model.eq('dixon_coles')].set_index('league')
    lower_ll = int(weighted.log_loss.lt(poisson.log_loss).sum())
    lower_rps = int(weighted.rps.lt(poisson.rps).sum())
    lower_dc = int(dc.log_loss.lt(poisson.log_loss).sum())
    boundary = ', '.join(chosen.loc[chosen.upper_boundary, 'league']) or 'None'
    text = f'''# Multi-League Statistical Evaluation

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

{markdown_table(chosen[['league', 'decay_xi', 'half_life_days', 'n_expected', 'n_predicted', 'n_scored', 'n_failed', 'log_loss', 'rps', 'upper_boundary']])}

Selected boundary optima: **{boundary}**. These remain grid limitations; no further
search was performed. Full candidate metrics are in `multi_league_decay_selection.csv`.
Validation metrics for the three final configurations (same eight-configuration
common sample within each league):

{markdown_table(selected_validation[['league', 'model', 'decay_xi', 'n_scored', 'log_loss', 'rps']])}

## Final test comparison

{markdown_table(comparison)}

`n_expected` counts all fixtures; `n_predicted` counts that configuration's valid
predictions; `n_scored` is the shared within-league intersection; `n_not_scored`
also includes valid predictions omitted because another configuration failed.
`n_failed` counts missing probability vectors. `fit_failure_dates` counts failed
fits per configuration; a date-wise failure can affect several match rows.

## Failures and coverage limitations

{markdown_table(failures) if len(failures) else 'No fitting or prediction failures.'}

Failure counts in this diagnostic table are configuration-match rows, not distinct
fixtures. Unknown teams have no eligible historical E0/SP1/D1/I1/F1 observations
in their respective league; no strength is invented. Convergence failures and
invalid grid/prediction failures retain explicit messages. These exclusions can
selectively omit difficult fixtures, so scores need not represent complete-season
performance. Common samples differ by league and between validation and test.

## Descriptive cross-league observations

Weighted Dixon-Coles has numerically lower test log loss than Poisson in
**{lower_ll}/5 leagues** and lower RPS in **{lower_rps}/5**. Unweighted Dixon-Coles
has numerically lower log loss than Poisson in **{lower_dc}/5**. These counts are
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
'''
    (root / 'docs/multi_league_results.md').write_text(text)
