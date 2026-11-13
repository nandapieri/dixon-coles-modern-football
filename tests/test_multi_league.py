"""League isolation and per-league validation-before-test orchestration."""
import json

import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern import models
from dixon_coles_modern.evaluation import evaluation_summary, select_decay
from dixon_coles_modern.prepare import LEAGUES, chronological, prepare_sheet


def fixtures(league,year=2023,n=12):
    raw=pd.DataFrame({'Div':[league]*n,'Date':pd.date_range(f'{year}-08-01',periods=n),
        'HomeTeam':['A','B','C']*(n//3),'AwayTeam':['B','C','A']*(n//3),
        'FTHG':[1]*n,'FTAG':[0]*n,'FTR':['H']*n})
    return prepare_sheet(raw,season=f'{year}/{str(year+1)[-2:]}',league=league,
        source_file=f'all-euro-data-{year}-{year+1}.xlsx',source_sha256='a'*64)[0]


@pytest.mark.parametrize('league',LEAGUES)
def test_same_team_labels_never_mix_league_histories(league,monkeypatch):
    data=fixtures(league)
    seen=[]
    def fitter(history,date,spec):
        assert history.league.eq(league).all()
        assert (history.date<date).all()
        seen.append(set(history.league))
        return object()
    monkeypatch.setattr(models,'fit_model',fitter)
    monkeypatch.setattr(models,'predict_outcomes',lambda *args:(np.array([.5,.3,.2]),1.))
    predictions=models.walk_forward(data.iloc[:9].copy(),data.iloc[9:].reset_index(drop=True),
        (models.ModelSpec('poisson'),models.ModelSpec('dixon_coles_weighted',.005)),league=league)
    assert seen and all(group=={league} for group in seen)
    assert predictions.league.eq(league).all()
    assert predictions.source_sheet.eq(league).all()


def test_mixed_leagues_rejected_even_with_identical_team_names():
    combined=chronological(pd.concat([fixtures('E0'),fixtures('SP1')],ignore_index=True))
    with pytest.raises(ValueError,match='cannot mix league'):
        models.fit_model(combined,pd.Timestamp('2024-01-01'),models.ModelSpec('poisson'))
    with pytest.raises(ValueError,match='requested league'):
        models.walk_forward(combined,fixtures('E0',2024),
                            (models.ModelSpec('poisson'),),league='E0')


def test_multi_league_freezes_each_choice_and_never_refits_e0(tmp_path,monkeypatch):
    tables=tmp_path/'results/tables'; tables.mkdir(parents=True)
    processed=tmp_path/'data/processed'; processed.mkdir(parents=True)
    (processed/'modelling_manifest.json').write_text(json.dumps({'selected_xi':.005,'input_sha256':{}}))
    specs=(models.ModelSpec('poisson'),models.ModelSpec('dixon_coles'),
        *(models.ModelSpec('dixon_coles_weighted',xi) for xi in models.REFINED_DECAY_GRID))
    def prediction_table(league,specifications):
        # One shared synthetic fixture for every configuration. All retain valid 1X2 vectors.
        return pd.DataFrame([dict(league=league,configuration=s.name,model=s.model,decay_xi=s.decay_xi,
            match_id=league+'_fixture',date=pd.Timestamp('2025-08-01'),observed_outcome='H',
            status='ok',p_home=.5 if s.decay_xi==.005 else .4,
            p_draw=.25 if s.decay_xi==.005 else .3,p_away=.25 if s.decay_xi==.005 else .3)
            for s in specifications])
    e0_val=prediction_table('E0',specs)
    e0_test=prediction_table('E0',(*specs[:2],models.ModelSpec('dixon_coles_weighted',.005)))
    vm,_=evaluation_summary(e0_val); tm,_=evaluation_summary(e0_test)
    _,selection=select_decay(vm)
    selection['half_life_days']=selection.decay_xi.map(lambda xi:np.inf if xi==0 else np.log(2)/xi)
    selection['upper_boundary']=False
    for name,table in [('validation_metrics',vm),('test_metrics',tm),('decay_selection',selection)]:
        table.to_csv(tables/f'premier_league_{name}.csv',index=False)
    frozen=set(); calls=[]
    def loader(root,partition,league='E0'):
        if partition=='test' and league!='E0':
            assert league in frozen
        return fixtures(league,{'development':2023,'validation':2024,'test':2025}[partition])
    def walker(initial,evaluation,specifications,progress,league):
        assert league!='E0'
        assert initial.league.eq(league).all() and evaluation.league.eq(league).all()
        if len(specifications)==3:
            assert league in frozen
            assert specifications[-1].decay_xi==.005
        calls.append((league,len(specifications)))
        return prediction_table(league,specifications)
    def selector(metrics):
        # The runner calls this exactly once per new league, never for E0.
        league=models.NEW_LEAGUES[len(frozen)]
        frozen.add(league)
        return select_decay(metrics)
    monkeypatch.setattr(models,'input_hashes',lambda root:{})
    monkeypatch.setattr(models,'e0_output_hashes',lambda root:{'original':'hash'})
    monkeypatch.setattr(models,'load_partition',loader)
    monkeypatch.setattr(models,'read_predictions',lambda path:e0_val.copy() if 'validation' in path.name else e0_test.copy())
    monkeypatch.setattr(models,'check_prediction_history',lambda *args:None)
    monkeypatch.setattr(models,'walk_forward',walker)
    monkeypatch.setattr(models,'select_decay',selector)
    result=models.run_multi_league(tmp_path,progress=None)
    assert result['selected_xi']=={league:.005 for league in LEAGUES}
    assert calls==[(league,count) for league in models.NEW_LEAGUES for count in (8,3)]
    assert len(result['multi_league_test_metrics'])==15
    imported=result['multi_league_test_predictions'].query("league=='E0'").reset_index(drop=True)
    pd.testing.assert_frame_equal(imported,e0_test)
