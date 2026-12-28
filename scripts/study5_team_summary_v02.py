"""Summarize prior match observations per prediction team without fitting models."""
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.study5_short_window_audit import load_fixtures

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_research_protocol/v0.2'
fx=load_fixtures(); fx['date']=pd.to_datetime(fx.date); fx['cycle']=fx.cycle.astype(str)
roles=pd.read_csv(OUT/'competition_cycle_role_matrix.csv',keep_default_na=False)
eval_cycles=roles[roles.proposed_role.isin(['initial_validation','out_of_sample'])][['gender','competition_code','cycle','proposed_role']]
fx=fx.merge(eval_cycles,left_on=['gender','code','cycle'],right_on=['gender','competition_code','cycle'],how='inner')
configs=[('uniform',f'uniform_{m}_months',m) for m in (3,6,12,18,24,36)] + [('uniform','uniform_expanding',None)]
configs += [('exponential',f'exponential_xi_{x:g}',None) for x in (.0009,.0018,.0036,.005,.007)]
configs += [('linear_finite_horizon',f'linear_T_{t}',t) for t in (180,365,730,1460)]
configs += [('season_geometric',f'season_gamma_{g:g}',None) for g in (.25,.5,.75,.9)]
records=[]
for (gender,code,comp),c in fx.groupby(['gender','code','competition'],sort=True):
    hist=c.sort_values('date')
    dates_by_team={}
    for team in sorted(set(hist.home)|set(hist.away)):
        dates=np.sort(pd.concat([hist.loc[hist.home.eq(team),'date'],hist.loc[hist.away.eq(team),'date']]).to_numpy(dtype='datetime64[ns]'))
        dates_by_team[team]=dates
    evals=c[c.proposed_role.isin(['initial_validation','out_of_sample'])]
    for (cycle,stage,date),g in evals.groupby(['cycle','proposed_role','date'],sort=True):
        teams=sorted(set(g.home)|set(g.away)); d=np.datetime64(date,'ns')
        exp_cut={m: np.datetime64(pd.Timestamp(date)-pd.DateOffset(months=m),'ns') for m in (3,6,12,18,24,36)}
        for family,cid,param in configs:
            for team in teams:
                td=dates_by_team[team]
                hi=int(np.searchsorted(td,d,side='left'))
                if family=='uniform' and param is not None:
                    lo=int(np.searchsorted(td,exp_cut[param],side='left')); n=hi-lo
                elif family=='linear_finite_horizon':
                    cutoff=np.datetime64(pd.Timestamp(date)-pd.Timedelta(days=int(param)),'ns')
                    lo=int(np.searchsorted(td,cutoff,side='right')); n=hi-lo
                else: n=hi
                records.append((gender,code,comp,cycle,stage,cid,team,int(n)))
obs=pd.DataFrame(records,columns=['gender','competition_code','competition','cycle','stage','configuration_id','team_id','team_training_observations'])
summary=obs.groupby(['gender','competition_code','competition','cycle','stage','configuration_id','team_id'],sort=True).team_training_observations.agg(
    prediction_team_dates='size',minimum='min',q10=lambda x:x.quantile(.1),median='median',q90=lambda x:x.quantile(.9),maximum='max',cold_start_dates=lambda x:int((x==0).sum())).reset_index()
summary['cold_start_pct']=100*summary.cold_start_dates/summary.prediction_team_dates
summary.to_csv(OUT/'team_training_observation_summary.csv',index=False)
fpd=pd.read_csv(OUT/'training_history_fingerprints.csv',keep_default_na=False)
for col in ['prediction_team_ess_min','prediction_team_ess_median','prediction_team_ess_max','prediction_team_cold_starts']:
    fpd[col]=pd.to_numeric(fpd[col])
ess=fpd.groupby(['gender','competition_code','competition','cycle','stage','configuration_id'],sort=True).agg(
    prediction_dates=('prediction_date','nunique'),median_team_ess_min=('prediction_team_ess_min','median'),
    median_team_ess=('prediction_team_ess_median','median'),median_team_ess_max=('prediction_team_ess_max','median'),
    max_cold_prediction_teams=('prediction_team_cold_starts','max'),dates_with_cold_teams=('prediction_team_cold_starts',lambda x:int((x>0).sum()))).reset_index()
ess.to_csv(OUT/'team_ess_preflight_summary.csv',index=False)
print(f'wrote {len(summary)} team-cycle-configuration summaries; no model fit')
