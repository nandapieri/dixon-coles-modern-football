import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern import models
from dixon_coles_modern.evaluation import check_probabilities
from dixon_coles_modern.prepare import chronological, prepare_sheet


def fixtures(n=80):
    rng=np.random.default_rng(14)
    names=['A','B','C','D']
    home=[names[i%4] for i in range(n)]
    away=[names[(i+1+(i//4)%3)%4] for i in range(n)]
    h=rng.poisson(1.6,n); a=rng.poisson(1.1,n)
    raw=pd.DataFrame(dict(Div='E0',Date=pd.date_range('2023-08-01',periods=n).to_pydatetime(),
        HomeTeam=home,AwayTeam=away,FTHG=h,FTAG=a,FTR=np.where(h>a,'H',np.where(h<a,'A','D'))))
    return prepare_sheet(raw,season='2023/24',league='E0',
        source_file='all-euro-data-2023-2024.xlsx',source_sha256='a'*64)[0]


@pytest.mark.parametrize('spec', [models.ModelSpec('poisson'), models.ModelSpec('dixon_coles'),
    models.ModelSpec('dixon_coles_weighted',.0018)])
def test_real_library_integration(spec):
    # A richer synthetic cohort avoids boundary optima in tiny toy samples.
    history=fixtures(240)
    fitted=models.fit_model(history,history.date.max()+pd.Timedelta(days=1),spec)
    p,mass=models.predict_outcomes(fitted,'A','B')
    check_probabilities([p])
    assert 0<mass<=1+1e-6


def test_day_boundaries_same_history_and_no_future_use(monkeypatch):
    data=fixtures(12)
    evaluation=data.iloc[8:].copy()
    # Two fixtures share a date; no one can train on the other.
    evaluation.loc[evaluation.index[1],'date']=evaluation.date.iloc[0]
    evaluation=chronological(evaluation)
    seen=[]
    def fake_fit(history,date,spec):
        assert (history.date<date).all()
        seen.append((date,spec.name,len(history)))
        return object()
    monkeypatch.setattr(models,'fit_model',fake_fit)
    monkeypatch.setattr(models,'predict_outcomes',lambda *args:(np.array([.5,.3,.2]),1.))
    specs=(models.ModelSpec('poisson'),models.ModelSpec('dixon_coles'))
    result=models.walk_forward(data.iloc[:8].copy(),evaluation,specs)
    assert len(result)==8
    assert result.groupby('date').n_training.nunique().eq(1).all()
    first=result[result.date.eq(evaluation.date.min())]
    assert first.n_training.eq(8).all()
    assert result.groupby('match_id').training_sha256.nunique().eq(1).all()
    assert len(seen)==evaluation.date.nunique()*2
    # Altering a future outcome must not change earlier predictions or training.
    changed=evaluation.copy()
    changed.loc[changed.index[-1],['full_time_home_goals','full_time_away_goals','full_time_result']]=[4,0,'H']
    again=models.walk_forward(data.iloc[:8].copy(),changed,specs)
    pd.testing.assert_frame_equal(result.iloc[:-2],again.iloc[:-2])


def test_fit_and_prediction_errors_are_retained(monkeypatch):
    data=fixtures(12)
    def fail_fit(*args):
        raise ValueError('Optimization failed')
    monkeypatch.setattr(models,'fit_model',fail_fit)
    rows=models.walk_forward(data.iloc[:8].copy(),data.iloc[8:].reset_index(drop=True),
                            (models.ModelSpec('poisson'),))
    assert len(rows)==4 and rows.status.eq('fit_failed').all()
    assert rows.p_home.isna().all()
    monkeypatch.setattr(models,'fit_model',lambda *args:object())
    def fail_prediction(*args):
        raise ValueError('Unknown team')
    monkeypatch.setattr(models,'predict_outcomes',fail_prediction)
    rows=models.walk_forward(data.iloc[:8].copy(),data.iloc[8:].reset_index(drop=True),
                            (models.ModelSpec('poisson'),))
    assert rows.status.eq('prediction_failed').all()
    assert rows.error.str.contains('Unknown team').all()


def test_invalid_grid_not_repaired():
    class Bad:
        def predict(self,*args,**kwargs):
            class Grid:
                grid=np.array([[1.1,-.1]])
            return Grid()
    with pytest.raises(ValueError,match='grid'):
        models.predict_outcomes(Bad(),'A','B')


def test_weight_units_and_base_date(monkeypatch):
    captured={}
    class Fake:
        fitted=True
        def __init__(self,*args,weights):
            captured['weights']=weights
        def fit(self,**kwargs):
            pass
    monkeypatch.setattr(models,'DixonColesGoalModel',Fake)
    history=fixtures(4)
    day=pd.Timestamp('2023-08-10')
    models.fit_model(history,day,models.ModelSpec('dixon_coles_weighted',.0018))
    expected=np.exp(-.0018*(day-history.date).dt.days.to_numpy())
    assert captured['weights']==pytest.approx(expected)
    with pytest.raises(ValueError,match='strictly before'):
        models.fit_model(history,history.date.max(),models.ModelSpec('poisson'))


def test_unknown_promoted_team_has_no_fabricated_probability():
    fitted=models.fit_model(fixtures(),pd.Timestamp('2024-01-01'),models.ModelSpec('poisson'))
    with pytest.raises(ValueError):
        models.predict_outcomes(fitted,'Newly Promoted','B')


def test_test_data_loaded_only_after_validation_selection(tmp_path,monkeypatch):
    events=[]
    original_loader=models.load_partition
    (tmp_path/'data/processed').mkdir(parents=True)
    def loader(root,partition):
        events.append(('load',partition))
        return fixtures(8)
    def walker(history,evaluation,specs,progress):
        events.append(('walk',tuple(specs)))
        return pd.DataFrame([{'configuration':spec.name,'model':spec.model,
                              'decay_xi':spec.decay_xi} for spec in specs])
    def summary(predictions):
        scores=predictions.copy()
        scores['n_scored']=8
        scores['log_loss']=[1.1 if xi==.0018 else 1.5 for xi in scores.decay_xi]
        return scores,['match']
    original=models.select_decay
    def selector(metrics):
        assert ('load','test') not in events
        events.append(('select','validation'))
        return original(metrics)
    monkeypatch.setattr(models,'load_partition',loader)
    monkeypatch.setattr(models,'walk_forward',walker)
    monkeypatch.setattr(models,'evaluation_summary',summary)
    monkeypatch.setattr(models,'select_decay',selector)
    results=models.run_experiment(tmp_path,progress=None)
    assert results['selected_xi']==.0018
    assert events.index(('select','validation'))<events.index(('load','test'))
    walks=[event[1] for event in events if event[0]=='walk']
    assert len(walks[0])==6 and len(walks[1])==3
    assert walks[1][-1].decay_xi==.0018
    with pytest.raises(ValueError,match='Only development'):
        original_loader(tmp_path,'ongoing_2026_27')


def test_task05_archive_is_created_once_and_checksum_protected(tmp_path):
    import json
    processed=tmp_path/'data/processed'
    tables=tmp_path/'results/tables'
    processed.mkdir(parents=True); tables.mkdir(parents=True)
    manifest={'decay_grid':models.DECAY_GRID,'selected_xi':.0036}
    (processed/'modelling_manifest.json').write_text(json.dumps(manifest))
    for name in ['validation_predictions','test_predictions','validation_metrics','test_metrics','decay_selection']:
        (tables/f'premier_league_{name}.csv').write_text('original\n1\n')
    archive=models.preserve_task05(tmp_path)
    original=(archive/'premier_league_test_predictions.csv').read_bytes()
    (tables/'premier_league_test_predictions.csv').write_text('changed current outputs\n')
    assert models.preserve_task05(tmp_path)==archive
    assert (archive/'premier_league_test_predictions.csv').read_bytes()==original
    (archive/'premier_league_test_predictions.csv').write_text('tampered\n')
    with pytest.raises(ValueError,match='archive changed'):
        models.preserve_task05(tmp_path)


def test_cached_histories_must_match_current_eligible_matches(monkeypatch):
    data=fixtures(12)
    monkeypatch.setattr(models,'fit_model',lambda *args:object())
    monkeypatch.setattr(models,'predict_outcomes',lambda *args:(np.array([.5,.3,.2]),1.))
    initial=data.iloc[:8].copy(); evaluation=data.iloc[8:].reset_index(drop=True)
    predictions=models.walk_forward(initial,evaluation,(models.ModelSpec('poisson'),))
    models.check_prediction_history(predictions,initial,evaluation)
    changed=predictions.copy(); changed.loc[0,'n_training']+=1
    with pytest.raises(ValueError,match='histories'):
        models.check_prediction_history(changed,initial,evaluation)
    with pytest.raises(ValueError,match='coverage'):
        models.check_prediction_history(predictions.iloc[1:],initial,evaluation)


def test_refinement_adds_only_requested_candidates_and_freezes_before_test(tmp_path,monkeypatch):
    import json
    events=[]
    archive=tmp_path/'data/processed/task05_modelling'
    archive.mkdir(parents=True)
    (tmp_path/'results/tables').mkdir(parents=True)
    (archive/'modelling_manifest.json').write_text(json.dumps({'input_sha256':{},'selected_xi':.0036}))
    old_specs=(models.ModelSpec('poisson'),models.ModelSpec('dixon_coles'),
        *(models.ModelSpec('dixon_coles_weighted',xi) for xi in models.DECAY_GRID))
    def predictions(specs):
        return pd.DataFrame([{'model':s.model,'configuration':s.name,'decay_xi':s.decay_xi,
                              'p_home':.5,'p_draw':.3,'p_away':.2} for s in specs])
    original_baselines=predictions(old_specs[:2])
    def loader(root,partition):
        if partition=='test':
            assert 'selected' in events
        events.append(('load',partition))
        return fixtures(8)
    def reader(path):
        if 'test' in path.name:
            assert 'selected' in events
            return predictions((*old_specs[:2],models.ModelSpec('dixon_coles_weighted',.0036)))
        return predictions(old_specs)
    def walker(initial,evaluation,specs,progress):
        events.append(('walk',specs))
        return predictions(specs)
    def summary(data):
        result=data[['model','configuration','decay_xi']].copy()
        result['n_scored']=8
        result['log_loss']=[1 if xi==.005 else 1.2 for xi in result.decay_xi]
        return result,['fixture']
    select=models.select_decay
    def selector(metrics):
        assert ('load','test') not in events
        events.append('selected')
        return select(metrics)
    monkeypatch.setattr(models,'input_hashes',lambda root:{})
    monkeypatch.setattr(models,'preserve_task05',lambda root:archive)
    monkeypatch.setattr(models,'load_partition',loader)
    monkeypatch.setattr(models,'read_predictions',reader)
    monkeypatch.setattr(models,'walk_forward',walker)
    monkeypatch.setattr(models,'check_prediction_history',lambda *args:None)
    monkeypatch.setattr(models,'evaluation_summary',summary)
    monkeypatch.setattr(models,'select_decay',selector)
    results=models.run_decay_refinement(tmp_path,progress=None)
    walks=[e[1] for e in events if isinstance(e,tuple) and e[0]=='walk']
    assert [s.decay_xi for s in walks[0]]==[.005,.007]
    assert len(walks[1])==1 and walks[1][0].decay_xi==.005
    assert results['selected_xi']==.005
    assert set(results['premier_league_validation_metrics'].decay_xi)==set(models.REFINED_DECAY_GRID)
    current=results['premier_league_test_predictions']
    pd.testing.assert_frame_equal(current[current.model.ne('dixon_coles_weighted')].reset_index(drop=True),original_baselines)
