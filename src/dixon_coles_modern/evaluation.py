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
