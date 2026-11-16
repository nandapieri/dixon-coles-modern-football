"""Pairing, loss definitions, whole-week resampling and centered inference tests."""
import json

import numpy as np
import pandas as pd
import pytest

from dixon_coles_modern import inference
from dixon_coles_modern.evaluation import log_loss, ranked_probability_score


def predictions():
    rows=[]
    for model,probability in [('poisson',.4),('dixon_coles',.5),('dixon_coles_weighted',.6)]:
        for i,day in enumerate(pd.date_range('2025-08-04',periods=4,freq='7D')):
            rows.append(dict(league='E0',match_id=f'm{i}',date=day,observed_outcome='H',
                model=model,status='ok',p_home=probability,p_draw=(1-probability)/2,
                p_away=(1-probability)/2))
    return pd.DataFrame(rows)


def pair_data():
    return pd.DataFrame({'league':['E0']*4,
        'week_start':pd.to_datetime(['2025-08-04']*3+['2025-08-11']),
        'log_loss_difference':[0.,0.,0.,10.], 'rps_difference':[0.,0.,0.,1.]})


def test_correct_matching_sign_and_coverage():
    data=predictions().sample(frac=1,random_state=7)
    paired,coverage=inference.paired_loss_differences(data,'poisson','dixon_coles')
    assert paired.match_id.tolist()==['m0','m1','m2','m3']
    assert paired.log_loss_difference.tolist()==pytest.approx([np.log(.5/.4)]*4)
    assert paired.rps_difference.gt(0).all()
    assert coverage.paired_matches.iloc[0]==4
    assert coverage.excluded_matches.iloc[0]==0
    reversed_pair,_=inference.paired_loss_differences(data,'dixon_coles','poisson')
    np.testing.assert_allclose(reversed_pair.log_loss_difference,-paired.log_loss_difference)


def test_metric_rows_match_existing_definitions():
    probs=np.array([[.2,.5,.3],[.7,.2,.1],[.1,.2,.7]])
    losses=inference.match_losses(['D','H','A'],probs)
    assert losses['log_loss'].mean()==pytest.approx(log_loss(['D','H','A'],probs))
    assert losses['rps'].mean()==pytest.approx(ranked_probability_score(['D','H','A'],probs))


def test_missing_predictions_use_pairwise_not_three_model_sample():
    data=predictions()
    unavailable=data.model.eq('dixon_coles_weighted') & data.match_id.eq('m0')
    data.loc[unavailable,'status']='prediction_failed'
    data.loc[unavailable,['p_home','p_draw','p_away']]=np.nan
    a,ca=inference.paired_loss_differences(data,'poisson','dixon_coles')
    b,cb=inference.paired_loss_differences(data,'dixon_coles','dixon_coles_weighted')
    assert len(a)==4 and len(b)==3
    assert ca.coverage_pct.iloc[0]==100
    assert cb.coverage_pct.iloc[0]==75
    assert cb.candidate_missing_or_invalid.iloc[0]==1
    assert cb.excluded_matches.iloc[0]==1
    # Completely absent model rows are likewise accounted for by the outer join.
    missing=data[~unavailable]
    _,coverage=inference.paired_loss_differences(missing,'dixon_coles','dixon_coles_weighted')
    assert coverage.total_eligible_fixtures.iloc[0]==4
    assert coverage.excluded_matches.iloc[0]==1


def test_invalid_probability_is_unavailable_not_repaired():
    data=predictions()
    data.loc[data.model.eq('dixon_coles') & data.match_id.eq('m0'),'p_home']=-.1
    pairs,coverage=inference.paired_loss_differences(data,'poisson','dixon_coles')
    assert len(pairs)==3 and coverage.excluded_matches.iloc[0]==1


def test_duplicate_and_conflicting_metadata_rejected():
    data=predictions()
    with pytest.raises(ValueError,match='Duplicate'):
        inference.paired_loss_differences(pd.concat([data,data.iloc[:1]]),'poisson','dixon_coles')
    data.loc[data.model.eq('dixon_coles') & data.match_id.eq('m0'),'observed_outcome']='A'
    with pytest.raises(ValueError,match='Inconsistent'):
        inference.paired_loss_differences(data,'poisson','dixon_coles')


def test_infinite_log_loss_stops_instead_of_selective_exclusion():
    data=predictions()
    mask=data.model.eq('poisson') & data.match_id.eq('m0')
    data.loc[mask,['p_home','p_draw','p_away']]=[0,.5,.5]
    with pytest.raises(ValueError,match='Nonfinite paired loss'):
        inference.paired_loss_differences(data,'poisson','dixon_coles')


def test_calendar_weeks_are_monday_sunday_and_include_year():
    dates=pd.Series(pd.to_datetime(['2025-12-29','2026-01-04','2026-01-05','2025-01-06']))
    weeks=inference.calendar_weeks(dates)
    assert weeks.tolist()==list(pd.to_datetime(['2025-12-29','2025-12-29','2026-01-05','2025-01-06']))


def test_block_resampling_retains_all_matches_and_unequal_sizes():
    pairs=pair_data()
    actual=inference.bootstrap_distribution(pairs,'log_loss_difference',100,42)
    draws=np.random.default_rng(42).integers(0,2,size=(100,2))
    expected=np.array([0.,10.])[draws].sum(axis=1)/np.array([3,1])[draws].sum(axis=1)
    np.testing.assert_array_equal(actual,expected)
    assert set(actual)=={0.,2.5,10.}  # Not equal-weight block means of 0, 5, 10.


def test_reproducibility_percentiles_and_valid_interval():
    pairs=pair_data()
    first=inference.block_bootstrap(pairs,'log_loss',300,123)
    assert first==inference.block_bootstrap(pairs,'log_loss',300,123)
    distribution=inference.bootstrap_distribution(pairs,'log_loss_difference',300,123)
    lower,upper=np.quantile(distribution,[.025,.975])
    assert first['ci_lower']==lower and first['ci_upper']==upper
    assert first['ci_lower']<=first['ci_upper']
    assert 0<first['p_value']<=1


def test_null_centered_p_value_not_uncentered_crossings():
    assert inference.centered_p_value(2.,[-1.,1.,2.,3.,5.])==pytest.approx(3/6)
    assert inference.centered_p_value(0.,[-1.,0.,1.])==1
    pairs=pair_data()
    observed=pairs.log_loss_difference.mean()
    raw=inference.bootstrap_distribution(pairs,'log_loss_difference',100,77)
    centered=pairs.copy()
    centered.log_loss_difference-=observed
    null=inference.bootstrap_distribution(centered,'log_loss_difference',100,77)
    np.testing.assert_allclose(null,raw-observed)
    expected=(1+np.count_nonzero(np.abs(null)>=abs(observed)))/101
    assert inference.centered_p_value(observed,raw)==expected


def test_pooled_match_weighting_not_equal_league_average():
    pairs=pd.DataFrame({'league':['E0']*18+['D1']*2,
        'week_start':pd.to_datetime(['2025-08-04']*9+['2025-08-11']*9+['2025-08-04','2025-08-11']),
        'log_loss_difference':[0.]*18+[1.]*2})
    result=inference.block_bootstrap(pairs,'log_loss',100,7)
    assert result['n_paired']==20
    assert result['n_week_blocks']==4
    assert result['mean_loss_difference']==.1  # Equal-league mean would be .5.
    np.testing.assert_allclose(inference.bootstrap_distribution(pairs,'log_loss_difference',100,7),.1)


def test_pooled_resampling_independent_with_original_block_counts_and_global_centering():
    left=pair_data()
    right=pair_data().iloc[:2].copy()
    right['league']='D1'
    right['week_start']=pd.to_datetime(['2025-08-04','2025-08-11'])
    right['log_loss_difference']=[2.,4.]
    pairs=pd.concat([left,right],ignore_index=True)
    rng=np.random.default_rng(9)
    # Sorted league order: D1, then E0, each samples exactly two blocks independently.
    d=rng.integers(0,2,size=(50,2)); e=rng.integers(0,2,size=(50,2))
    expected=(np.array([2.,4.])[d].sum(axis=1)+np.array([0.,10.])[e].sum(axis=1))/(2+np.array([3,1])[e].sum(axis=1))
    actual=inference.bootstrap_distribution(pairs,'log_loss_difference',50,9)
    np.testing.assert_allclose(actual,expected)
    shifted=pairs.copy(); shifted.log_loss_difference-=pairs.log_loss_difference.mean()
    np.testing.assert_allclose(inference.bootstrap_distribution(shifted,'log_loss_difference',50,9),
                               actual-pairs.log_loss_difference.mean(),atol=1e-14)


def test_holm_adjustment_and_order():
    np.testing.assert_allclose(inference.holm_adjust([.01,.04,.03]),[.03,.06,.06])
    np.testing.assert_allclose(inference.holm_adjust([.04,.01]),[.04,.02])
    np.testing.assert_allclose(inference.holm_adjust([0,1]),[0,1])
    with pytest.raises(ValueError):
        inference.holm_adjust([-.1,.5])


def test_missing_required_file_stops_without_reconstruction(tmp_path):
    with pytest.raises(FileNotFoundError,match='no reconstruction'):
        inference.load_frozen_predictions(tmp_path)
    assert not (tmp_path/'results/tables/statistical_inference_pooled.csv').exists()


def test_end_to_end_counts_holm_families_and_no_model_calls(tmp_path,monkeypatch):
    from dixon_coles_modern import models
    def forbidden(*args,**kwargs):
        raise AssertionError('No fit, prediction or tuning is allowed')
    for name in ['fit_model','predict_outcomes','walk_forward','select_decay']:
        monkeypatch.setattr(models,name,forbidden)
    rows=[]
    for league in inference.LEAGUES:
        sample=predictions(); sample['league']=league
        sample['match_id']=sample.match_id.map(lambda value:league+value)
        rows.append(sample)
    data=pd.concat(rows,ignore_index=True)
    monkeypatch.setattr(inference,'load_frozen_predictions',lambda root:data.copy())
    monkeypatch.setattr(inference,'inference_input_hashes',lambda root:{'original':'hash'})
    (tmp_path/'results/tables').mkdir(parents=True)
    (tmp_path/'data/processed').mkdir(parents=True)
    results=inference.run_inference(tmp_path,n_bootstrap=2000,seed=3)
    by_league=results['statistical_inference_by_league']
    pooled=results['statistical_inference_pooled']
    assert len(by_league)==20 and len(pooled)==4
    assert pooled.n_paired.eq(20).all()
    for metric,group in pooled.groupby('metric'):
        assert len(group)==2
        np.testing.assert_allclose(group.p_value_holm,inference.holm_adjust(group.p_value))
    before={p.name:p.read_bytes() for p in (tmp_path/'results/tables').glob('*.csv')}
    inference.run_inference(tmp_path,n_bootstrap=2000,seed=3)
    assert before=={p.name:p.read_bytes() for p in (tmp_path/'results/tables').glob('*.csv')}
    assert json.loads((tmp_path/'data/processed/inference_manifest.json').read_text())['seed']==3


def frozen_artifacts(root):
    tables=root/'results/tables'; tables.mkdir(parents=True)
    processed=root/'data/processed'; processed.mkdir(parents=True)
    all_predictions=[]
    for league in inference.LEAGUES:
        sample=predictions().copy()
        sample['league']=league
        sample['match_id']=sample.match_id.map(lambda value:league+value)
        sample['season']='2025/26'
        sample['source_file']='all-euro-data-2025-2026.xlsx'
        sample['source_sheet']=league
        sample['source_row']=sample.match_id.map(lambda value:int(value[-1])+2)
        sample['training_first_date']=pd.Timestamp('2020-08-01')
        sample['training_last_date']=pd.Timestamp('2025-05-01')
        sample['n_training']=1000
        sample['raw_grid_mass']=1.
        sample['error']=''
        sample['decay_xi']=np.where(sample.model.eq('dixon_coles_weighted'),.005,0)
        sample['configuration']=sample.model.map(lambda m:'dixon_coles_weighted_xi_0.005' if m=='dixon_coles_weighted' else m)
        all_predictions.append(sample)
    data=pd.concat(all_predictions,ignore_index=True)
    data.to_csv(tables/'multi_league_test_predictions.csv',index=False)
    data[data.league.eq('E0')].to_csv(tables/'premier_league_test_predictions.csv',index=False)
    expected=data.groupby(['league','model']).size().reset_index(name='n_expected')
    expected.to_csv(tables/'multi_league_test_metrics.csv',index=False)
    pd.DataFrame({'league':inference.LEAGUES,'decay_xi':[.005]*5,'selected':[True]*5}).to_csv(
        tables/'multi_league_decay_selection.csv',index=False)
    (processed/'multi_league_manifest.json').write_text(json.dumps({
        'selected_xi':{league:.005 for league in inference.LEAGUES},
        'selection_partition':'validation_2024_25'}))
    (processed/'modelling_manifest.json').write_text(json.dumps({
        'selected_xi':.005,'selection_partition':'validation_2024_25'}))
    return tables


def test_frozen_loader_checks_e0_overlap_once_and_configuration(tmp_path):
    tables=frozen_artifacts(tmp_path)
    data=inference.load_frozen_predictions(tmp_path)
    assert len(data)==60 and data.league.eq('E0').sum()==12
    assert not data.duplicated(['league','match_id','model']).any()
    changed=pd.read_csv(tables/'multi_league_test_predictions.csv')
    changed.loc[changed.league.eq('D1') & changed.model.eq('dixon_coles_weighted'),'decay_xi']=.007
    changed.to_csv(tables/'multi_league_test_predictions.csv',index=False)
    with pytest.raises(ValueError,match='frozen configuration'):
        inference.load_frozen_predictions(tmp_path)


def test_e0_disagreement_not_silently_deduplicated(tmp_path):
    tables=frozen_artifacts(tmp_path)
    changed=pd.read_csv(tables/'premier_league_test_predictions.csv')
    changed.loc[0,['p_home','p_draw','p_away']]=[.5,.3,.2]
    changed.to_csv(tables/'premier_league_test_predictions.csv',index=False)
    with pytest.raises(AssertionError):
        inference.load_frozen_predictions(tmp_path)


def test_missing_prediction_schema_is_explicit(tmp_path):
    tables=frozen_artifacts(tmp_path)
    changed=pd.read_csv(tables/'multi_league_test_predictions.csv').drop(columns='p_home')
    changed.to_csv(tables/'multi_league_test_predictions.csv',index=False)
    with pytest.raises(ValueError,match='schema is incomplete'):
        inference.load_frozen_predictions(tmp_path)
