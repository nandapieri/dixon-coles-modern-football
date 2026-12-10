import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern.cross_league_analysis import (
    association, poisson_residuals, summarize_rho, verify_zero_decay,
)


def test_associations_use_finite_pairs_and_midrank_ties():
    x = pd.Series([1., 2., 2., 4., np.inf, np.nan])
    y = pd.Series([0., 1., 1., 2., 99., -99.])
    result = association(x, y)
    assert result['n'] == 4
    assert result['spearman'] == pytest.approx(1)
    assert result['pearson'] < 1
    assert association(x * 0, y)['status'] == 'constant variable'
    assert np.isnan(association(x[:2], y[:2])['pearson'])


def test_scoreline_contrast_does_not_depend_on_combined_residual():
    stats = poisson_residuals([.02, -.02, -.02, .02])
    assert stats['combined'] == pytest.approx(0)
    assert stats['mae'] == pytest.approx(.02)
    assert stats['rmse'] == pytest.approx(.02)
    assert stats['contrast'] == pytest.approx(.02)


def test_rho_summaries_exclude_failed_fits_and_keep_signs():
    fits = pd.DataFrame({'date': pd.date_range('2025-01-01', periods=3),
                         'fit_status': ['ok', 'ok', 'fit_failed'], 'rho': [-.1, .2, np.nan]})
    row = summarize_rho(fits)
    assert row['rho_median'] == pytest.approx(.05)
    assert row['rho_median_abs'] == pytest.approx(.15)
    assert row['rho_negative_share'] == .5
    with pytest.raises(ValueError, match='distinct fit dates'):
        summarize_rho(pd.concat([fits, fits.iloc[:1]]))


def test_zero_decay_matches_fixture_by_key_and_validates_probabilities():
    frame = pd.DataFrame([
        ('dixon_coles', 'm1', 'ok', .5, .25, .25),
        ('dixon_coles_weighted', 'm1', 'ok', .5, .25, .25),
    ], columns=['model','match_id','status','p_home','p_draw','p_away'])
    assert verify_zero_decay(frame) == 0
    frame.loc[1, 'p_home'] = .4
    with pytest.raises(ValueError, match='predictions disagree'):
        verify_zero_decay(frame)
