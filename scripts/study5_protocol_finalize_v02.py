"""Finalize lightweight Study 5 v0.2 summaries from pre-fit date-level matrices."""
from pathlib import Path
from itertools import combinations
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_research_protocol/v0.2'
fpd=pd.read_csv(OUT/'training_history_fingerprints.csv',keep_default_na=False)
support=pd.read_csv(OUT/'fixture_configuration_support.csv',keep_default_na=False)
configs=pd.read_csv(OUT/'experimental_configuration_matrix.csv') if (OUT/'experimental_configuration_matrix.csv').exists() else None

# Configuration definitions, unique 20-row grid.
rows=[]
for m in (3,6,12,18,24,36,None):
    label='expanding' if m is None else f'{m}_months'
    rows.append(dict(configuration_id=f'uniform_{label}',family='uniform',input_history=label,nominal_length='expanding' if m is None else f'{m} calendar months',parameter='',parameter_value='',formula='w=1 for match dates in [d-H,d); expanding: all t<d',effective_support='finite calendar window' if m else 'expanding archive',zero_weight_rule='filter before team universe, ESS and fit'))
for xi in (.0009,.0018,.0036,.005,.007):
    rows.append(dict(configuration_id=f'exponential_xi_{xi:g}',family='exponential',input_history='expanding',nominal_length='expanding archive',parameter='xi_per_day',parameter_value=xi,formula=f'w=exp(-{xi:g}*age_days)',effective_support='expanding; strictly positive in archived age range',zero_weight_rule='filter any numerical zero before team universe, ESS and fit'))
for t in (180,365,730,1460):
    rows.append(dict(configuration_id=f'linear_T_{t}',family='linear_finite_horizon',input_history='expanding',nominal_length=f'{t} days effective horizon',parameter='T_days',parameter_value=t,formula=f'w=max(0,1-age_days/{t})',effective_support=f'finite: age_days < {t}',zero_weight_rule='filter before team universe, ESS and fit'))
for gamma in (.25,.5,.75,.9):
    rows.append(dict(configuration_id=f'season_gamma_{gamma:g}',family='season_geometric',input_history='expanding',nominal_length='expanding archive',parameter='gamma_per_cycle',parameter_value=gamma,formula=f'w={gamma:g}^cycle_age',effective_support='expanding; positive for all prior cycles',zero_weight_rule='filter any zero before team universe, ESS and fit'))
assert len(rows)==20
pd.DataFrame(rows).to_csv(OUT/'experimental_configuration_matrix.csv',index=False)

# Date-level support to fixture-level coverage summaries; no claim of model success.
keys=['gender','competition_code','competition','cycle','stage','date','configuration_id']
merged=support.merge(fpd,left_on=['gender','competition_code','competition','cycle','stage','date','configuration_id'],right_on=['gender','competition_code','competition','cycle','stage','prediction_date','configuration_id'],how='inner',suffixes=('_support',''))
merged['candidate_fixture_count']=pd.to_numeric(merged.candidate_fixture_count)
merged['positive_weight_matches']=pd.to_numeric(merged.positive_weight_matches)
merged['prediction_team_cold_starts']=pd.to_numeric(merged.prediction_team_cold_starts)
merged['prediction_team_count']=pd.to_numeric(merged.prediction_team_count)
merged['full_flag']=merged.full_window_available.map(lambda v: str(v).lower()=='true')
merged['cold_slots_approx']=merged.prediction_team_cold_starts*merged.candidate_fixture_count/merged.prediction_team_count.clip(lower=1)
summary=[]
for (gender,cid),g in merged.groupby(['gender','configuration_id'],sort=True):
    n=int(g.candidate_fixture_count.sum()); eligible=g.positive_weight_matches.gt(0)
    finite_window = g.weight_family.iloc[0]=='linear_finite_horizon' or (g.weight_family.iloc[0]=='uniform' and cid!='uniform_expanding')
    summary.append(dict(gender=gender,configuration_id=cid,weight_family=g.weight_family.iloc[0],candidate_validation_and_oos_fixtures=n,
      fixtures_with_positive_training_support=int(g.loc[eligible,'candidate_fixture_count'].sum()),
      fixtures_with_empty_positive_support=int(g.loc[~eligible,'candidate_fixture_count'].sum()),
      full_window_applicability='finite' if finite_window else 'not applicable: unbounded support',
      full_window_available_fixture_count=int(g.loc[g.full_flag,'candidate_fixture_count'].sum()) if finite_window else '',
      full_window_available_pct=round(100*g.loc[g.full_flag,'candidate_fixture_count'].sum()/n,3) if n and finite_window else '',
      positive_weight_matches_median=g.positive_weight_matches.median(),positive_weight_matches_q10=g.positive_weight_matches.quantile(.1),positive_weight_matches_q90=g.positive_weight_matches.quantile(.9),
      realized_history_span_days_median=pd.to_numeric(g.realized_positive_history_span_days,errors='coerce').median(),
      competition_ess_median=pd.to_numeric(g.competition_weighted_ess,errors='coerce').median(),
      prediction_team_ess_min_median=pd.to_numeric(g.prediction_team_ess_min,errors='coerce').median(),
      prediction_team_ess_median_median=pd.to_numeric(g.prediction_team_ess_median,errors='coerce').median(),
      prediction_team_ess_max_median=pd.to_numeric(g.prediction_team_ess_max,errors='coerce').median(),
      cold_start_team_count_sum=int(g.prediction_team_cold_starts.sum()),cold_start_team_slots_approx_pct=round(100*g.cold_slots_approx.sum()/(2*n),3) if n else 0,
      support_note='pre-fit history availability; model convergence and successful forecast intersections unknown'))
pd.DataFrame(summary).to_csv(OUT/'window_coverage_summary.csv',index=False)

# Pairwise and all-20 candidate support intersections. These are pre-fit availability intersections.
inter=[]
for (gender,code,comp,cycle,stage),g in fpd.groupby(['gender','competition_code','competition','cycle','stage'],sort=True):
    pivot=g.pivot(index='prediction_date',columns='configuration_id',values='positive_weight_matches').fillna(0)
    counts=support[(support.gender.eq(gender)) & support.competition_code.eq(code) & support.cycle.eq(cycle) & support.stage.eq(stage)]\
      .drop_duplicates('date').set_index('date').candidate_fixture_count.astype(int)
    fixture_n={cid:int(counts.reindex(pivot.index).fillna(0)[pivot[cid].gt(0)].sum()) for cid in pivot.columns}
    for a,b in combinations(sorted(pivot.columns),2):
        ok=pivot[a].gt(0)&pivot[b].gt(0)
        inter.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,stage=stage,intersection_type='pairwise',configuration_a=a,configuration_b=b,
          candidate_fixture_intersection=int(counts.reindex(pivot.index[ok]).fillna(0).sum()),denominator_candidate_fixtures=int(counts.sum()),forecast_success_intersection='unknown until fitted predictions'))
    ok=pivot.gt(0).all(axis=1)
    inter.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,stage=stage,intersection_type='all_20',configuration_a='all_20',configuration_b='',
      candidate_fixture_intersection=int(counts.reindex(pivot.index[ok]).fillna(0).sum()),denominator_candidate_fixtures=int(counts.sum()),forecast_success_intersection='unknown until fitted predictions'))
    depth_ids=[f'uniform_{m}_months' for m in (3,6,12,18,24,36)]+['uniform_expanding']
    depth_ok=pivot[depth_ids].gt(0).all(axis=1)
    inter.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,stage=stage,intersection_type='all_7_uniform_depths',configuration_a='all_7_uniform_depths',configuration_b='',
      candidate_fixture_intersection=int(counts.reindex(pivot.index[depth_ok]).fillna(0).sum()),denominator_candidate_fixtures=int(counts.sum()),forecast_success_intersection='unknown until fitted predictions'))
    weighting_ids=['uniform_expanding']+[c for c in pivot.columns if c.startswith(('exponential_','linear_T_','season_gamma_'))]
    weighting_ok=pivot[weighting_ids].gt(0).all(axis=1)
    inter.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,stage=stage,intersection_type='all_14_expanding_weight_candidates',configuration_a='all_14_expanding_weight_candidates',configuration_b='',
      candidate_fixture_intersection=int(counts.reindex(pivot.index[weighting_ok]).fillna(0).sum()),denominator_candidate_fixtures=int(counts.sum()),forecast_success_intersection='unknown until fitted predictions'))
pd.DataFrame(inter).to_csv(OUT/'candidate_fixture_intersection_preflight.csv',index=False)

# Rolling-selection event count; selection consumes stored predictions, not extra candidate fits.
roles=pd.read_csv(OUT/'competition_cycle_role_matrix.csv',keep_default_na=False)
oos=roles[roles.proposed_role.eq('out_of_sample')]
strategies={'best_uniform_window':7,'best_positive_exponential':5,'best_linear_horizon':4,'best_season_geometric':4,'best_overall_expanding_weight':14}
out=[]
for (gender,code,comp),g in oos.groupby(['gender','competition_code','competition'],sort=True):
    folds=len(g)
    for s,k in strategies.items(): out.append(dict(gender=gender,competition_code=code,competition=comp,oos_folds=folds,selection_strategy=s,candidate_configurations=k,fixed_initial_selection_events=1,rolling_reselection_events=max(0,folds-1),additional_model_fits_if_candidates_cached=0))
pd.DataFrame(out).to_csv(OUT/'rolling_reselection_workload.csv',index=False)

# Add fixture-level candidate forecast row counts alongside date/configuration fit requests.
workload=pd.read_csv(OUT/'computational_workload_estimate.csv')
base=support[support.configuration_id.eq('uniform_expanding')].groupby(['gender','stage']).candidate_fixture_count.sum()
fixture_den=[]
for r in workload.itertuples():
    n=int(base.loc[r.gender].sum()) if r.stage=='all_unique' else int(base.loc[(r.gender,r.stage)])
    fixture_den.append(n)
workload['candidate_fixture_denominator']=fixture_den
workload['expected_forecast_output_rows_20_configs']=[n*20 for n in fixture_den]
workload.to_csv(OUT/'computational_workload_estimate.csv',index=False)
print('finalized v0.2 summaries from pre-fit matrices; no model fit')
