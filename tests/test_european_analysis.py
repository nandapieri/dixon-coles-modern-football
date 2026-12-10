import pandas as pd
import pytest

from dixon_coles_modern.european_analysis import (
    ADDITIONS, EUROPE, annotate_missing, pooled_results, prediction_summaries,
)


def test_fixed_european_competition_codes():
    assert EUROPE == ('E0', 'SP1', 'D1', 'I1', 'F1', 'SP2', 'I2', 'P1', 'E2', 'N1', 'D2')
    assert len(set(ADDITIONS)) == 6


def test_pooled_means_respect_cohort_sizes_and_competition_weights():
    losses = pd.DataFrame([
        ('pairwise', 'A', 'log_loss', 1, 1.0, .8, .2),
        ('pairwise', 'A', 'log_loss', 3, 1.2, 1.3, -.1),
        ('three_model', 'A', 'log_loss', 1, 1.4, 1.2, .2),
        ('three_model', 'A', 'log_loss', 1, .9, .8, .1),
    ], columns=['sample', 'comparison', 'metric', 'n_common',
                'baseline_loss', 'candidate_loss', 'delta'])
    pooled = pooled_results(losses).set_index(['sample', 'weighting'])
    assert pooled.loc[('pairwise', 'match_weighted'), 'delta'] == pytest.approx(-.025)
    assert pooled.loc[('pairwise', 'equal_competition'), 'delta'] == pytest.approx(.05)
    assert pooled.loc[('three_model', 'match_weighted'), 'n_common'] == 2
    assert pooled.loc[('three_model', 'match_weighted'), 'delta'] == pytest.approx(.15)


def test_missing_diagnostics_identify_nonfinite_units():
    frame = pd.DataFrame({'league': ['D1', 'P1', 'N1'], 'x': [10, float('inf'), 40],
                          'y': [.1, .2, float('nan')]})
    result = annotate_missing(pd.DataFrame([dict(predictor='x', outcome='y', n=1)]), frame)
    assert result.loc[0, 'missing_n'] == 2
    assert result.loc[0, 'missing_units'] == 'P1, N1'


def test_pairwise_and_common_three_scores_use_distinct_fixture_intersections():
    models = ['poisson', 'dixon_coles', 'dixon_coles_weighted']
    rows = []
    for match_id, probabilities in [('m1', [.4, .5, .6]), ('m2', [.5, .4, None])]:
        for model, p_home in zip(models, probabilities):
            rows.append(dict(league='D1', match_id=match_id, configuration=model,
                             model=model, date='2026-01-01', decay_xi=0, observed_outcome='H',
                             status='ok' if p_home is not None else 'fit_failed',
                             p_home=p_home, p_draw=.2, p_away=None if p_home is None else .8-p_home))
    scores = prediction_summaries(pd.DataFrame(rows))
    comparison = scores.loc[scores.comparison.eq('A') & scores.metric.eq('log_loss')].set_index('sample')
    assert comparison.loc['pairwise', 'n_common'] == 2
    assert comparison.loc['pairwise', 'delta'] == pytest.approx(0)
    assert comparison.loc['three_model', 'n_common'] == 1
    assert comparison.loc['three_model', 'delta'] == pytest.approx(.22314355131420976)
