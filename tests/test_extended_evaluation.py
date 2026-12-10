import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern.extended_evaluation import split_matches
from dixon_coles_modern.extended_results import low_score_statistics, paired_metrics, rho_statistics


def test_splits_use_calendar_for_argentina_and_original_seasons_for_europe():
    dates = pd.to_datetime(['2024-06-30', '2024-07-01', '2025-07-01'])
    matches = pd.DataFrame({
        'league': ['ARG'] * 3 + ['E0'] * 3,
        'date': list(dates) * 2,
        'season': ['2024 Copa', '2024 Liga', '2025 Clausura', '2023/24', '2024/25', '2025/26'],
    })
    split, summary = split_matches(matches)
    assert split['ARG']['test'].season.tolist() == ['2025 Clausura']
    assert split['E0']['development'].season.tolist() == ['2023/24']
    assert summary.n_matches.eq(1).all()
    assert summary.calendar_mismatches.eq(0).all()


def test_rho_summaries_reject_fixture_weighting():
    fits = pd.DataFrame({
        'league': 'ARG', 'phase': 'test', 'configuration': 'dixon_coles',
        'model': 'dixon_coles', 'decay_xi': 0., 'fit_status': 'ok',
        'date': pd.to_datetime(['2025-10-01', '2025-10-02']), 'rho': [-.1, .2],
    })
    row = rho_statistics(fits).iloc[0]
    assert row.n_successful_fits == 2
    assert row['median'] == pytest.approx(.05)
    assert (row.n_negative, row.n_positive) == (1, 1)
    with pytest.raises(ValueError, match='unique'):
        rho_statistics(pd.concat([fits, fits.iloc[:1]]))


def test_diagnostics_use_common_matches_and_pairwise_losses_use_their_own_sample():
    rows = []
    for model in ('poisson', 'dixon_coles', 'dixon_coles_weighted'):
        for fixture in (1, 2):
            rows.append(dict(league='ARG', model=model, match_id=fixture,
                             status='prediction_failed' if model.endswith('weighted') and fixture == 2 else 'ok',
                             p_home=.4 if model == 'poisson' else .5,
                             p_draw=.3, p_away=.3 if model == 'poisson' else .2,
                             observed_outcome='H', full_time_home_goals=1, full_time_away_goals=0,
                             p_0_0=.15, p_1_0=.12, p_0_1=.09, p_1_1=.11,
                             p_0_0_rho_off=.1, p_1_0_rho_off=.15, p_0_1_rho_off=.1, p_1_1_rho_off=.12))
    predictions = pd.DataFrame(rows)
    low = low_score_statistics(predictions)
    assert low.n_common.eq(1).all()
    event = low.loc[low.model.eq('poisson') & low.scoreline.eq('combined')].iloc[0]
    assert event.expected_count == pytest.approx(.47)
    assert event.observed_count == 1
    pairs = paired_metrics(predictions)
    assert pairs.loc[pairs.comparison.eq('A'), 'paired_matches'].eq(2).all()
    assert pairs.loc[pairs.comparison.eq('B'), 'paired_matches'].eq(1).all()
    assert pairs.loc[pairs.comparison.eq('A') & pairs.metric.eq('log_loss'), 'delta'].iloc[0] == pytest.approx(
        np.log(.5/.4))


def test_rho_off_uses_same_rates_and_preserves_four_cell_mass():
    from penaltyblog.models.football_probability_grid import FootballProbabilityGrid, create_dixon_coles_grid

    from dixon_coles_modern.extended_evaluation import OFF_COLUMNS, SCORE_COLUMNS, score_prediction

    class Model:
        def get_params(self):
            return {'rho': -.1}

        def predict(self, home, away, *, max_goals, normalize):
            assert max_goals == 20
            base = create_dixon_coles_grid(1.4, .9, rho=0, max_goals=max_goals - 1).grid.copy()
            base[:2, :2] *= [[1 + .1*1.4*.9, 1 - .1*1.4], [1 - .1*.9, 1 + .1]]
            return FootballProbabilityGrid(base, 1.4, .9, normalize=normalize)

    values = score_prediction(Model(), 'A', 'B', diagnostics=True)
    enabled = [values[column] for column in SCORE_COLUMNS]
    disabled = [values[column] for column in OFF_COLUMNS]
    assert sum(enabled) == pytest.approx(sum(disabled), abs=1e-14)
    assert enabled[0] > disabled[0]
    assert enabled[1] < disabled[1]
    assert values['expected_home_goals'] == 1.4
