import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern.evaluation import (
    check_probabilities, evaluation_summary, log_loss, ranked_probability_score, select_decay,
)


def test_perfect_predictions():
    p = np.eye(3)
    assert log_loss(['H', 'D', 'A'], p) == 0
    assert ranked_probability_score(['H', 'D', 'A'], p) == 0


def test_uniform_and_hand_calculated_scores():
    assert log_loss(['H', 'D', 'A'], np.ones((3, 3))/3) == pytest.approx(np.log(3))
    assert ranked_probability_score(['H', 'D', 'A'], np.ones((3, 3))/3) == pytest.approx(2/9)
    assert log_loss(['D'], [[.2, .5, .3]]) == pytest.approx(-np.log(.5))
    assert ranked_probability_score(['D'], [[.2, .5, .3]]) == pytest.approx((.2**2 + .3**2)/2)
    assert ranked_probability_score(['H'], [[0, 0, 1]]) == 1
    assert ranked_probability_score(['H'], [[0, 1, 0]]) == .5
    assert np.isinf(log_loss(['H'], [[0, 1, 0]]))


@pytest.mark.parametrize('p', [[[.2,.2,.2]], [[-1,1,1]], [[np.nan,0,1]],
    [[np.inf,0,0]], [[1,0]], [], [1,0,0]])
def test_invalid_probabilities_rejected(p):
    with pytest.raises(ValueError):
        check_probabilities(p)


def test_bad_labels_and_lengths():
    with pytest.raises(ValueError):
        log_loss(['X'], [[.2,.3,.5]])
    with pytest.raises(ValueError):
        ranked_probability_score(['H','A'], [[.2,.3,.5]])


def test_common_cohort_accounts_for_failures():
    rows=[]
    for model in ['poisson','dixon_coles']:
        for i in range(3):
            rows.append(dict(configuration=model,model=model,decay_xi=0,match_id=str(i),
                date='2024-08-01',observed_outcome='H',p_home=.5,p_draw=.3,p_away=.2,
                status='prediction_failed' if (i==1 and model=='poisson') else 'ok'))
    metrics, common = evaluation_summary(pd.DataFrame(rows))
    assert common == ['0','2']
    assert metrics.n_scored.tolist() == [2,2]
    assert metrics.n_failed.tolist() == [1,0]
    assert metrics.n_not_scored.tolist() == [1,1]
    assert metrics.log_loss.tolist() == pytest.approx([-np.log(.5)]*2)


def test_selection_uses_validation_log_loss_with_smaller_xi_tiebreak():
    metrics=pd.DataFrame({'configuration':['a','b','c'], 'model':['dixon_coles_weighted']*3,
        'decay_xi':[.0036,0,.0018], 'log_loss':[1.1,1.,1.], 'rps':[.1,.4,.2], 'n_scored':[10]*3})
    xi, selection=select_decay(metrics)
    assert xi==0
    assert selection.selected.sum()==1
    assert selection.selection_partition.eq('validation_2024_25').all()
