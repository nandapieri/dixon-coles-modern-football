import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern.european_inference import apply_holm
from dixon_coles_modern.european_resampling import (
    association_bootstrap, association_statistics, interval, permutation_indices,
    permutation_test, pooled_draws, temporal_draws,
)
from dixon_coles_modern.inference import bootstrap_distribution, centered_p_value


def data():
    return pd.DataFrame(dict(
        league=['D1'] * 4 + ['E0'] * 3,
        week_start=pd.to_datetime(['2025-06-30'] * 3 + ['2025-07-14',
                                  '2025-07-07', '2025-07-14', '2025-07-14']),
        log_loss_difference=[0., 0., 0., 10., 4., 4., 4.],
        rps_difference=[0., 0., 0., 1., .4, .4, .4],
    ))


def test_weekly_match_weighted_bootstrap_matches_study_one():
    pairs = data()
    draws = temporal_draws(pairs, replications=200, seed=42)
    actual = pooled_draws(draws, 'match_weighted')[:, 0]
    expected = bootstrap_distribution(pairs, 'log_loss_difference', 200, 42)
    np.testing.assert_array_equal(actual, expected)
    np.testing.assert_allclose(pooled_draws(draws, 'equal_competition')[:, 0],
                               (draws['sums'][:, 0, 0]/draws['counts'][:, 0] + 4.)/2.)
    np.testing.assert_array_equal(temporal_draws(pairs, replications=200, seed=42)['counts'], draws['counts'])


def test_adjacent_weeks_and_synchronized_empty_cells():
    pairs = data()
    separate = temporal_draws(pairs, weeks=2, replications=200, seed=7)
    assert separate['occupied'].tolist() == [2, 2]
    sync = temporal_draws(pairs, synchronized=True, replications=200, seed=7)
    draws = np.random.default_rng(7).integers(3, size=(200, 3))
    expected = np.array([[3, 0], [0, 1], [1, 2]])[draws].sum(axis=1)
    np.testing.assert_array_equal(sync['counts'], expected)
    invalid = (expected == 0).any(axis=1)
    assert invalid.any()
    np.testing.assert_array_equal(np.isnan(pooled_draws(sync, 'match_weighted')[:, 0]), invalid)


def test_exact_permutation_handles_ties_and_constants():
    result = permutation_test([0, 1, 2], [1, 2, 3])
    assert result['permutation_replications'] == 6
    assert result['pearson'] == pytest.approx(2/6)
    assert result['spearman'] == pytest.approx(2/6)
    tied = permutation_test([0, 0, 1], [0, 0, 1])
    assert tied['spearman'] == pytest.approx(1/3)
    constant = permutation_test([1, 1, 1], [1, 2, 3])
    assert np.isnan(constant['pearson'])
    assert constant['permutation_method'] == 'undefined'


def test_monte_carlo_permutations_preserve_rows_and_use_plus_one():
    x = np.arange(9)
    indices = permutation_indices(9, draws=103, seed=42)
    np.testing.assert_array_equal(np.sort(indices, axis=1), np.tile(x, (103, 1)))
    permuted = association_statistics(x, x[indices])['pearson']
    actual = permutation_test(x, x, draws=103, seed=42)
    assert actual['pearson'] == (1 + (np.abs(permuted) >= 1-1e-14).sum())/104
    assert actual['pearson'] > 0


def test_pair_and_cluster_bootstraps_audit_degenerate_draws():
    x, y = np.arange(4), np.arange(4)*2+1
    ordinary = association_bootstrap(x, y, replications=200, seed=42)
    assert interval(ordinary['pearson'])['invalid_replications'] > 0
    assert interval(ordinary['slope'])['ci_lower'] == 2.
    country = np.array(['one', 'one', 'two', 'two'])
    clustered = association_bootstrap(x, y, clusters=country, replications=200, seed=42)
    assert interval(clustered['pearson'])['invalid_replications'] == 0
    assert interval(clustered['slope'])['ci_lower'] == 2.


def test_holm_families_do_not_borrow_tests_from_other_families():
    table = pd.DataFrame({'testing_family': ['F1', 'F2', 'F2', None], 'p_value': [.03, .03, .01, np.nan]})
    summary = apply_holm(table)
    assert summary.family_size.tolist() == [1, 2, 2]
    assert summary.p_value_holm.tolist() == pytest.approx([.03, .03, .02])
    assert np.isnan(table.p_value_holm.iloc[3])
    assert centered_p_value(0., [0., 0.]) == 1.
