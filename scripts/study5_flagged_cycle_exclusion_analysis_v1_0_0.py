#!/usr/bin/env python3
"""Task 35C selection, evaluation, and registered inference for flagged-cycle exclusion."""
from __future__ import annotations
import json, hashlib, time
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
from scripts import study5_statistical_inference_v1_0_0 as inf
from scripts import study5_temporal_weighting_evaluation_v1_0_0 as weighting
from scripts import study5_historical_window_evaluation_v1_0_0 as hist

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/tables/study5_flagged_cycle_exclusion/v1.0.0'
PREF=ROOT/'results/tables/study5_flagged_cycle_exclusion_preflight/v1.0.0'
T31=ROOT/'results/tables/study5_historical_window_evaluation/v1.0.0';T32=ROOT/'results/tables/study5_temporal_weighting_evaluation/v1.0.0'
T33=ROOT/'results/tables/study5_cross_season_stability/v1.0.0';T35=ROOT/'results/tables/study5_statistical_inference/v1.0.0'
STRATEGIES=['best_uniform_window','best_positive_exponential','best_linear_horizon','best_season_geometric','best_overall_expanding_weight']
FAMILY_CANDIDATES={'best_uniform_window':inf.UNIFORM,'best_positive_exponential':weighting.EXP,
 'best_linear_horizon':weighting.LIN,'best_season_geometric':weighting.SEA,
 'best_overall_expanding_weight':['uniform_expanding']+inf.NONUNIFORM}
TIE={'best_uniform_window':hist.TIE_ORDER,'best_positive_exponential':weighting.EXP,
 'best_linear_horizon':list(reversed(weighting.LIN)),'best_season_geometric':list(reversed(weighting.SEA))}

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def select_cycle(v:pd.DataFrame,strategy:str,threshold:int)->dict:
 candidates=FAMILY_CANDIDATES[strategy];sc=inf.forecast_metrics(v)
 wide=sc.pivot(index='fixture_key',columns='configuration_id',values='log_loss')
 common=wide.dropna(subset=candidates) if all(c in wide.columns for c in candidates) else wide.iloc[0:0]
 denom=int(v.fixture_key.nunique());n=len(common);fraction=n/denom if denom else 0
 adequate=n>=threshold and fraction>=0.8
 chosen='';best=np.nan;tied=[];sel_ess=np.nan
 if adequate:
  means={c:float(common[c].mean()) for c in candidates};best=min(means.values());tied=[c for c in candidates if abs(means[c]-best)<=1e-12]
  if strategy=='best_overall_expanding_weight':
   if 'uniform_expanding' in tied: chosen='uniform_expanding'
   else:
    ess=sc[sc.fixture_key.isin(common.index)].drop_duplicates(['fixture_key','configuration_id'])
    em={c:float(ess.loc[ess.configuration_id.eq(c),'competition_weighted_ess'].mean()) for c in tied}
    mx=max(em.values()); tied2=[c for c in tied if em[c]==mx];chosen=sorted(tied2)[0];sel_ess=mx
  else:chosen=next((c for c in TIE[strategy] if c in tied),sorted(tied)[0])
  if strategy!='best_overall_expanding_weight':
   z=sc[(sc.fixture_key.isin(common.index))&sc.configuration_id.eq(chosen)];sel_ess=float(z.competition_weighted_ess.mean()) if len(z) else np.nan
 return {'cycle':str(v.cycle.iloc[0]) if len(v) else '', 'strategy':strategy,'threshold':threshold,'candidate_configurations':';'.join(candidates),
  'candidate_fixtures':denom,'successful_common_fixtures':n,'successful_common_fraction':fraction,'adequacy_required_fixtures':threshold,
  'adequacy_required_fraction':0.8,'selection_status':'selected' if chosen else f'unavailable_{threshold}_80','selected_configuration':chosen,
  'validation_log_loss':best if chosen else np.nan,'selected_mean_competition_ess':sel_ess,'tied_configurations':';'.join(tied),
  'tie_tolerance':1e-12,'selection_common_fixture_keys':set(common.index.astype(str))}

def make_choice(selection:pd.DataFrame,strategy:str,threshold:int)->pd.DataFrame:
 z=selection[selection.strategy.eq(strategy)&selection.threshold.eq(threshold)].copy()
 return z.rename(columns={'selected_configuration':'chosen','selection_status':'chosen_status'})

def create_selected(base:pd.DataFrame,choices:pd.DataFrame,label:str)->pd.DataFrame:
 return inf.selected_forecasts(base,choices,label,'chosen','chosen_status')

def score_selected_from_cycle(raw:pd.DataFrame,choice:dict,strategy:str,selector:str,threshold:int,fold:int,oos_cycle:str)->pd.DataFrame:
 cyc=oos_cycle; cfg=choice['selected_configuration'];z=raw[raw.cycle.astype(str).eq(cyc)].copy()
 u=z.drop_duplicates(['gender','competition_code','cycle','fixture_key'])[['gender','competition_code','competition','cycle','fixture_key','prediction_date','home_goals','away_goals','observed_outcome']]
 if cfg:
  f=z[z.configuration_id.eq(cfg)].copy();f=inf.forecast_metrics(f)
  out=u.merge(f[['gender','competition_code','cycle','fixture_key','status','p_home','p_draw','p_away','log_loss','rps','configuration_id','full_window_available']],on=['gender','competition_code','cycle','fixture_key'],how='left',validate='one_to_one')
  out['status']=out.status.fillna('missing_selected_configuration');out['forecast_valid']=out.status.eq('ok')&out.log_loss.notna()&out.rps.notna()
 else:
  out=u.copy();out['status']='selection_unavailable';out['p_home']=np.nan;out['p_draw']=np.nan;out['p_away']=np.nan;out['log_loss']=np.nan;out['rps']=np.nan;out['configuration_id']='';out['full_window_available']=False;out['forecast_valid']=False
 out['strategy']=strategy;out['selector']=selector;out['adequacy_threshold']=threshold;out['oos_fold_index']=fold
 out['selection_status']=choice['selection_status'];out['selected_configuration']=cfg
 out['date']=pd.to_datetime(out.prediction_date);out['configuration_label']=selector+'_'+strategy;out['effective_configuration_id']=out.configuration_id
 return out

def main():
 started=time.perf_counter();OUT.mkdir(parents=True,exist_ok=True)
 # Revalidate all prior artifacts and the preflight just before analysis.
 pre=inf.preflight()
 bmanifest=json.loads((PREF/'artifact_integrity_manifest.json').read_text())
 for r in bmanifest['artifacts']:
  p=ROOT/r['path']
  if not p.is_file() or sha(p)!=r['sha256']:raise RuntimeError('Task35B integrity mismatch: '+r['path'])
 sens=pd.read_parquet(OUT/'wsl_validation_oos_predictions.parquet')
 if len(sens)!=7920 or sens.duplicated(['cycle','prediction_date','configuration_id','fixture_key']).any():raise RuntimeError('Task35C forecast archive integrity/row check failed')
 val=sens[sens.stage.eq('initial_validation')].copy();oos_wsl=sens[sens.stage.eq('out_of_sample')].copy()
 if val.cycle.nunique()!=1 or set(oos_wsl.cycle.astype(str))!={'2023/24','2024/25'}:raise RuntimeError('Unexpected WSL validation/OOS cycles')
 # Initial and preceding-cycle re-selection, both registered adequacy thresholds.
 selections=[]
 for cyc,z in sens.groupby('cycle',sort=True):
  if str(cyc) not in {'2022/23','2023/24'}:continue
  for st in STRATEGIES:
   for th in (40,100):selections.append(select_cycle(z,st,th))
 selection=pd.DataFrame([{k:v for k,v in x.items() if k!='selection_common_fixture_keys'} for x in selections])
 selection.to_csv(OUT/'wsl_chronological_selection_ledger.csv',index=False,lineterminator='\n')
 # Validation-selected fixed H1/H2 choices for all competitions; only WSL rows are replaced.
 raw_oos=pd.read_parquet(T32/'oos_predictions.parquet');raw_oos=raw_oos[~((raw_oos.gender.eq('women'))&(raw_oos.competition_code.eq('WSL')))]
 raw_oos=pd.concat([raw_oos,oos_wsl],ignore_index=True,sort=False)
 base=inf.std_forecasts(raw_oos);configs={c:inf.std_forecasts(raw_oos[raw_oos.configuration_id.eq(c)],config=c) for c in inf.UNIFORM+inf.NONUNIFORM}
 universe=base[['gender','competition_code','competition','cycle','fixture_key','date']].drop_duplicates()
 if universe.duplicated(['gender','competition_code','cycle','fixture_key']).any():raise RuntimeError('OOS denominator fixture duplicates')
 # Build combined selectors, retaining other competitions' frozen initial selections.
 sel31=pd.read_csv(T31/'fixed_uniform_window_selection_manifest.csv');sel31=sel31[~((sel31.gender.eq('women'))&(sel31.competition_code.eq('WSL')))]
 fixed1=pd.read_csv(T31/'fixed_uniform_window_selection_manifest.csv')
 fixed1=fixed1[~((fixed1.gender.eq('women'))&(fixed1.competition_code.eq('WSL')))]
 # Replace Task31 WSL selector row with task35C selected values.
 w40=selection[(selection.strategy.eq('best_uniform_window'))&(selection.cycle.eq('2022/23'))&(selection.threshold.eq(40))].iloc[0]
 w100=selection[(selection.strategy.eq('best_uniform_window'))&(selection.cycle.eq('2022/23'))&(selection.threshold.eq(100))].iloc[0]
 fixed1=pd.concat([fixed1,pd.DataFrame([{'gender':'women','competition_code':'WSL','competition':'England — WSL','selected_configuration':w40.selected_configuration,'selection_status':w40.selection_status,
  'selection_sensitivity_100_configuration':w100.selected_configuration,'selection_sensitivity_100_status':'selected_100' if str(w100.selection_status).startswith('selected') else w100.selection_status}])],ignore_index=True)
 fixed2=pd.read_csv(T32/'fixed_selection_manifest.csv');fixed2=fixed2[~((fixed2.gender.eq('women'))&(fixed2.competition_code.eq('WSL')))]
 for st in STRATEGIES[1:]:
  r40=selection[(selection.strategy.eq(st))&(selection.cycle.eq('2022/23'))&(selection.threshold.eq(40))].iloc[0]
  r100=selection[(selection.strategy.eq(st))&(selection.cycle.eq('2022/23'))&(selection.threshold.eq(100))].iloc[0]
  fixed2=pd.concat([fixed2,pd.DataFrame([{'gender':'women','competition_code':'WSL','competition':'England — WSL','selection_strategy':st,
   'selected_configuration':r40.selected_configuration,'selection_status':r40.selection_status,'sensitivity_100_configuration':r100.selected_configuration,
   'sensitivity_100_status':'selected_100' if str(r100.selection_status).startswith('selected') else r100.selection_status}])],ignore_index=True)
 fixed_forecasts={40:{},100:{}}
 choices31_40=fixed1.copy();choices31_40['chosen']=choices31_40.selected_configuration;choices31_40['chosen_status']=choices31_40.selection_status
 choices31_100=fixed1.copy();choices31_100['chosen']=choices31_100.selection_sensitivity_100_configuration;choices31_100['chosen_status']=choices31_100.selection_sensitivity_100_status
 fixed_forecasts[40]['best_uniform_window']=create_selected(base,choices31_40,'H1_best_uniform_40')
 fixed_forecasts[100]['best_uniform_window']=create_selected(base,choices31_100,'H1_best_uniform_100')
 for th in (40,100):
  for st in STRATEGIES[1:]:
   q=fixed2[fixed2.selection_strategy.eq(st)].copy()
   if th==40:q['chosen']=q.selected_configuration;q['chosen_status']=q.selection_status
   else:q['chosen']=q.sensitivity_100_configuration;q['chosen_status']=q.sensitivity_100_status
   fixed_forecasts[th][st]=create_selected(base,q,st+f'_{th}')
 # Make fixed and rolling H3 ledgers/forecasts for all competitions with WSL reselected by past cycle only.
 ledger=[];wsl_h3={}
 for st in STRATEGIES:
  for th in (40,100):
   for cyc,fold,prev in [('2023/24',1,'2022/23'),('2024/25',2,'2023/24')]:
    fixed=selection[(selection.strategy.eq(st))&(selection.threshold.eq(th))&(selection.cycle.eq('2022/23'))].iloc[0]
    roll=selection[(selection.strategy.eq(st))&(selection.threshold.eq(th))&(selection.cycle.eq(prev))].iloc[0]
    if prev=='2022/23' and (fixed.selected_configuration!=roll.selected_configuration or fixed.selection_status!=roll.selection_status):raise RuntimeError('First-fold fixed/rolling selection mismatch')
    if hist.cycle_year(prev)>=hist.cycle_year(cyc):raise RuntimeError('Selection leakage: validation cycle is not prior to OOS')
    ledger.extend([{'gender':'women','competition_code':'WSL','strategy':st,'adequacy_threshold':th,'selector':'fixed','oos_cycle':cyc,'oos_fold_index':fold,
      'validation_cycle':'2022/23','selection_status':fixed.selection_status,'selected_configuration':fixed.selected_configuration,'successful_common_fixtures':fixed.successful_common_fixtures,
      'successful_common_fraction':fixed.successful_common_fraction,'no_future_information':True},
     {'gender':'women','competition_code':'WSL','strategy':st,'adequacy_threshold':th,'selector':'rolling','oos_cycle':cyc,'oos_fold_index':fold,
      'validation_cycle':prev,'selection_status':roll.selection_status,'selected_configuration':roll.selected_configuration,'successful_common_fixtures':roll.successful_common_fixtures,
      'successful_common_fraction':roll.successful_common_fraction,'no_future_information':True}])
    wsl_h3[(th,st,'fixed',cyc)]=score_selected_from_cycle(sens,fixed,st,'fixed',th,fold,cyc)
    wsl_h3[(th,st,'rolling',cyc)]=score_selected_from_cycle(sens,roll,st,'rolling',th,fold,cyc)
 pd.DataFrame(ledger).to_csv(OUT/'wsl_fixed_rolling_selection_ledger.csv',index=False,lineterminator='\n')
 h3frames={}
 old33=pd.read_parquet(T33/'fixed_rolling_selected_forecasts.parquet')
 flags=raw_oos[['gender','competition_code','cycle','fixture_key','configuration_id','full_window_available']].drop_duplicates()
 for th in (40,100):
  z=old33[old33.adequacy_threshold.eq(th)].copy();z=z[~((z.gender.eq('women'))&(z.competition_code.eq('WSL')))]
  z=z.rename(columns={'prediction_date':'date'});z['forecast_valid']=z.status.eq('ok')&z.log_loss.notna()&z.rps.notna();z['configuration_label']=z.selector+'_'+z.strategy;z['effective_configuration_id']=z.configuration_id
  z=z.merge(flags,on=['gender','competition_code','cycle','fixture_key','configuration_id'],how='left',validate='many_to_one')
  for st in STRATEGIES:
   for selector in ('fixed','rolling'):
    pieces=[wsl_h3[(th,st,selector,c)] for c in ('2023/24','2024/25')]
    w=pd.concat(pieces,ignore_index=True)
    h3frames[(th,st,selector)]=pd.concat([z[(z.strategy.eq(st))&(z.selector.eq(selector))][['gender','competition_code','competition','cycle','fixture_key','date','status','forecast_valid','observed_outcome','log_loss','rps','configuration_label','oos_fold_index','effective_configuration_id','full_window_available']],
      w[['gender','competition_code','competition','cycle','fixture_key','date','status','forecast_valid','observed_outcome','log_loss','rps','configuration_label','oos_fold_index','effective_configuration_id','full_window_available']]],ignore_index=True)
 # Persist all H3 fixed/rolling rows as sensitivity output (other competitions bytewise equivalent source rows).
 h3out=pd.concat([v.assign(strategy=k[1],selector=k[2],adequacy_threshold=k[0]) for k,v in h3frames.items()],ignore_index=True)
 h3out['date']=pd.to_datetime(h3out.date,errors='coerce')
 h3out.to_parquet(OUT/'fixed_rolling_selected_forecasts.parquet',index=False,compression='zstd')
 # Configuration performance/coverage and matched primary-vs-sensitivity fixture comparisons for WSL.
 sw=inf.forecast_metrics(sens);sw_oos=sw[sw.cycle.astype(str).isin(['2023/24','2024/25'])].copy();primary=pd.concat([pd.read_parquet(T32/'validation_predictions.parquet'),pd.read_parquet(T32/'oos_predictions.parquet')],ignore_index=True)
 primary=primary[(primary.gender.eq('women'))&(primary.competition_code.eq('WSL'))&primary.cycle.isin(['2023/24','2024/25'])].copy();primary=inf.forecast_metrics(primary)
 perf=[];matched=[]
 for cid in inf.UNIFORM+inf.NONUNIFORM:
  a=sw_oos[sw_oos.configuration_id.eq(cid)];p=primary[primary.configuration_id.eq(cid)];den=len(a)
  good=a[a.forecast_valid]
  perf.append({'configuration_id':cid,'fixture_denominator':den,'successful_forecasts':len(good),'coverage':len(good)/den if den else np.nan,
   'fit_failed_rows':int(a.status.eq('fit_failed').sum()),'prediction_failed_rows':int(a.status.eq('prediction_failed').sum()),'empty_support_rows':int(a.status.eq('empty_positive_support').sum()),
   'log_loss':good.log_loss.mean(),'rps':good.rps.mean(),'positive_training_matches_median':a.training_matches.median(),'team_cold_start_fixture_rows':int(a.prediction_team_cold_starts.gt(0).sum())})
  j=p[['cycle','fixture_key','status','log_loss','rps']].merge(a[['cycle','fixture_key','status','log_loss','rps']],on=['cycle','fixture_key'],suffixes=('_primary','_sensitivity'),validate='one_to_one')
  pair=j[j.status_primary.eq('ok')&j.status_sensitivity.eq('ok')]
  matched.append({'configuration_id':cid,'matched_successful_fixtures':len(pair),'primary_log_loss':pair.log_loss_primary.mean(),'sensitivity_log_loss':pair.log_loss_sensitivity.mean(),
   'primary_minus_sensitivity_log_loss':(pair.log_loss_primary-pair.log_loss_sensitivity).mean(),'primary_rps':pair.rps_primary.mean(),'sensitivity_rps':pair.rps_sensitivity.mean(),
   'primary_minus_sensitivity_rps':(pair.rps_primary-pair.rps_sensitivity).mean(),'primary_successful_rows':int(p.status.eq('ok').sum()),'sensitivity_successful_rows':int(a.status.eq('ok').sum())})
 pd.DataFrame(perf).to_csv(OUT/'wsl_configuration_performance_coverage.csv',index=False,lineterminator='\n')
 pd.DataFrame(matched).to_csv(OUT/'wsl_primary_sensitivity_matched_fixtures.csv',index=False,lineterminator='\n')
 fail=(sw_oos[sw_oos.status.ne('ok')].groupby(['configuration_id','status','error'],dropna=False).size().rename('forecast_rows').reset_index())
 fitfailed=sw_oos[sw_oos.status.eq('fit_failed')].drop_duplicates('fit_cache_key').groupby(['configuration_id','error'],dropna=False).size().rename('unique_failed_fit_keys').reset_index()
 fail['diagnostic_level']='forecast_row';fitfailed=fitfailed.rename(columns={'error':'failure_reason'});fitfailed['status']='fit_failed_unique_fit_key';fitfailed=fitfailed.rename(columns={'unique_failed_fit_keys':'forecast_rows'});fitfailed['diagnostic_level']='unique_fit_key'
 fail=fail.rename(columns={'error':'failure_reason'});pd.concat([fail,fitfailed],ignore_index=True,sort=False).to_csv(OUT/'failure_reason_diagnostics.csv',index=False,lineterminator='\n')
 selection.to_csv(OUT/'wsl_selection_eligibility_and_configuration.csv',index=False,lineterminator='\n')
 # Registered H1/H2/H3 plus C1/C2 contrasts, same definitions and bootstrap implementation as Task35.
 contrasts=[];summaries=[];competition_rows=[];all_dates={}
 for (g,c),d in universe.groupby(['gender','competition_code']):all_dates[(g,str(c))]=sorted(pd.to_datetime(d.date).dropna().unique())
 for c in inf.WINDOWS:
  for g in ('men','women'):
   j,ii=inf.pair_data(configs['uniform_expanding'],configs[c],'H1',c,'uniform_expanding',c,'fixed',40);ii['gender']=g;contrasts.append((j[j.gender.eq(g)],ii))
 for g in ('men','women'):
  j,ii=inf.pair_data(configs['uniform_expanding'],fixed_forecasts[40]['best_uniform_window'],'H1','best_uniform_window','uniform_expanding','best_uniform_window','selected',40);ii['gender']=g;contrasts.append((j[j.gender.eq(g)],ii))
 for st in STRATEGIES[1:]:
  for g in ('men','women'):
   j,ii=inf.pair_data(configs['uniform_expanding'],fixed_forecasts[40][st],'H2',st,'uniform_expanding',st,'selected',40);ii['gender']=g;contrasts.append((j[j.gender.eq(g)],ii))
 for st in STRATEGIES:
  for g in ('men','women'):
   j,ii=inf.pair_data(h3frames[(40,st,'fixed')],h3frames[(40,st,'rolling')],'H3',st,'fixed_'+st,'rolling_'+st,'rolling',40);ii['gender']=g;contrasts.append((j[j.gender.eq(g)],ii))
 for a,b in combinations(inf.UNIFORM,2):
  for g in ('men','women'):
   j,ii=inf.pair_data(configs[a],configs[b],'C1',a+'_vs_'+b,a,b,'pairwise',40);ii['gender']=g;contrasts.append((j[j.gender.eq(g)],ii))
 for c in inf.NONUNIFORM:
  for g in ('men','women'):
   j,ii=inf.pair_data(configs['uniform_expanding'],configs[c],'C2',c,'uniform_expanding',c,'fixed',40);ii['gender']=g;contrasts.append((j[j.gender.eq(g)],ii))
 for j,ii in contrasts:
  ref=configs.get(ii['reference']);cand=configs.get(ii['candidate'])
  if ii['family']=='H1' and ii['contrast_id']=='best_uniform_window':cand=fixed_forecasts[40]['best_uniform_window']
  if ii['family']=='H2':cand=fixed_forecasts[40][ii['contrast_id']]
  if ii['family']=='H3':ref=h3frames[(40,ii['contrast_id'],'fixed')];cand=h3frames[(40,ii['contrast_id'],'rolling')]
  sm,cr=inf.point_summary(j,ii,universe,ref,cand);summaries.append(sm);competition_rows.extend(cr)
 pd.DataFrame(summaries).to_csv(OUT/'registered_contrast_effects_and_coverage.csv',index=False,lineterminator='\n')
 pd.DataFrame(competition_rows).to_csv(OUT/'competition_level_effect_estimates.csv',index=False,lineterminator='\n')
 boot=[]
 for fam in ('H1','H2','H3','C1','C2'):
  fs=[x for x in contrasts if x[1]['family']==fam]
  for metric in ('log_loss','rps'):
   for L in (28,7,14,56):
    for mode in ('fixed_competition','hierarchical'):
     boot.extend(inf.bootstrap_group(fs,all_dates,'women',fam,metric,L,mode))
  print(f'flagged-cycle inference complete: {fam}',flush=True)
 bdf=inf.holm(pd.DataFrame(boot));bdf.to_csv(OUT/'bootstrap_inference_flagged_cycle_exclusion.csv',index=False,lineterminator='\n')
 primary_inf=pd.read_csv(T35/'bootstrap_inference_all_registered_and_sensitivities.csv')
 primary_inf=primary_inf[(primary_inf.bootstrap_mode.eq('fixed_competition'))&(primary_inf.block_days.eq(28))&(primary_inf.gender.eq('women'))]
 primary_effects=pd.read_csv(T35/'registered_contrast_effects_and_coverage.csv')
 primary_effects=primary_effects[primary_effects.gender.eq('women')]
 sens_primary=bdf[(bdf.bootstrap_mode.eq('fixed_competition'))&(bdf.block_days.eq(28))]
 sens_primary=sens_primary.merge(pd.DataFrame(summaries),on=['family','contrast_id','gender'],how='left',suffixes=('','_effect'))
 compare=sens_primary.merge(primary_inf[['family','contrast_id','gender','metric','bootstrap_p_value','holm_adjusted_p_value','ci95_low','ci95_high']],
  on=['family','contrast_id','gender','metric'],how='left',suffixes=('_sensitivity','_primary'))
 compare=compare.merge(primary_effects[['family','contrast_id','gender','paired_fixtures','equal_competition_log_loss_difference','match_weighted_log_loss_difference',
  'equal_competition_rps_difference','match_weighted_rps_difference']],on=['family','contrast_id','gender'],how='left',suffixes=('','_primary_effect'))
 compare.to_csv(OUT/'primary_vs_flagged_exclusion_registered_inference.csv',index=False,lineterminator='\n')
 # Sensitivity-100 selected effects, descriptive and no new multiplicity family.
 s100=[]
 for family,names in [('H1',['best_uniform_window']),('H2',STRATEGIES[1:])]:
  for st in names:
   j,ii=inf.pair_data(configs['uniform_expanding'],fixed_forecasts[100][st],family,st,'uniform_expanding',st,'selection_100',100)
   ii['gender']='women';j=j[j.gender.eq('women')];sm,_=inf.point_summary(j,ii,universe,configs['uniform_expanding'],fixed_forecasts[100][st]);s100.append(sm)
 for st in STRATEGIES:
  j,ii=inf.pair_data(h3frames[(100,st,'fixed')],h3frames[(100,st,'rolling')],'H3',st,'fixed_'+st,'rolling_'+st,'selection_100',100)
  ii['gender']='women';j=j[j.gender.eq('women')];sm,_=inf.point_summary(j,ii,universe,h3frames[(100,st,'fixed')],h3frames[(100,st,'rolling')]);s100.append(sm)
 pd.DataFrame(s100).to_csv(OUT/'selection_100_sensitivity_effects.csv',index=False,lineterminator='\n')
 # Registered point-estimate sensitivities: all-20 common support, full-window support, and post-initial H3 folds.
 all20=(base[base.forecast_valid].groupby(['gender','competition_code','cycle','fixture_key']).effective_configuration_id.nunique().reset_index(name='n_successful_configurations'))
 all20=all20[all20.n_successful_configurations.eq(20)]
 supplemental=[];season_rows=[]
 for j,ii in contrasts:
  ref=configs.get(ii['reference']);cand=configs.get(ii['candidate'])
  if ii['family']=='H1' and ii['contrast_id']=='best_uniform_window':cand=fixed_forecasts[40]['best_uniform_window']
  if ii['family']=='H2':cand=fixed_forecasts[40][ii['contrast_id']]
  if ii['family']=='H3':ref=h3frames[(40,ii['contrast_id'],'fixed')];cand=h3frames[(40,ii['contrast_id'],'rolling')]
  if ref is None or cand is None:continue
  jf,ifull=inf.pair_data(ref,cand,ii['family'],ii['contrast_id'],ii['reference'],ii['candidate'],ii['contrast_kind'],40,full_window=True)
  jf=jf[jf.gender.eq(ii['gender'])];ifull['gender']=ii['gender'];ss,_=inf.point_summary(jf,ifull,universe,ref,cand)
  supplemental.append({**ss,'sensitivity':'full_window_available','status':'point estimate and coverage'})
  j20=j.merge(all20[['gender','competition_code','cycle','fixture_key']],on=['gender','competition_code','cycle','fixture_key'],how='inner',validate='many_to_one')
  s20,_=inf.point_summary(j20,ii,universe,ref,cand);supplemental.append({**s20,'sensitivity':'all20_configuration_common_successful_fixtures','status':'point estimate and coverage'})
  if ii['family']=='H3':
   jp,ipost=inf.pair_data(ref,cand,'H3',ii['contrast_id'],ii['reference'],ii['candidate'],'post_initial_fold',40,fold_min=2)
   jp=jp[jp.gender.eq(ii['gender'])];ipost['gender']=ii['gender'];post_keys=ref.loc[ref.oos_fold_index.gt(1),['gender','competition_code','cycle']].drop_duplicates();post_universe=universe.merge(post_keys,on=['gender','competition_code','cycle'],how='inner')
   sp,_=inf.point_summary(jp,ipost,post_universe,ref,cand);supplemental.append({**sp,'sensitivity':'post_initial_fold','status':'point estimate and coverage'})
  if len(j):
   q=j.groupby(['competition_code','competition','cycle'],as_index=False).agg(paired_fixtures=('fixture_key','size'),log_loss_difference=('log_loss_difference','mean'),rps_difference=('rps_difference','mean'))
   for r in q.to_dict('records'):season_rows.append({**{k:ii[k] for k in ('family','contrast_id','gender','reference','candidate')},**r})
 pd.DataFrame(supplemental).to_csv(OUT/'registered_common_sample_and_temporal_sensitivities.csv',index=False,lineterminator='\n')
 pd.DataFrame(season_rows).to_csv(OUT/'competition_season_effect_estimates.csv',index=False,lineterminator='\n')
 primary_ledger=pd.read_csv(T33/'chronological_selection_ledger.csv');primary_ledger=primary_ledger[(primary_ledger.gender.eq('women'))&(primary_ledger.competition_code.eq('WSL'))]
 newledger=pd.DataFrame(ledger);piv=newledger.pivot_table(index=['gender','competition_code','strategy','adequacy_threshold','oos_cycle'],columns='selector',values=['selection_status','selected_configuration'],aggfunc='first').reset_index()
 piv.columns=['_'.join(str(x) for x in c if str(x)) if isinstance(c,tuple) else str(c) for c in piv.columns]
 selection_compare=primary_ledger.merge(piv,left_on=['gender','competition_code','strategy','adequacy_threshold','target_cycle'],right_on=['gender','competition_code','strategy','adequacy_threshold','oos_cycle'],how='outer',suffixes=('_primary','_sensitivity'))
 selection_compare.to_csv(OUT/'primary_vs_sensitivity_selection_eligibility.csv',index=False,lineterminator='\n')
 summary={'preflight':'PASS','protocol_version':'1.0.0','validation_selection_cycles':['2022/23','2023/24'],'oos_cycles':['2023/24','2024/25'],
  'selection_rows':len(selection),'first_fold_fixed_rolling_agreement':True,'chronological_leakage_checks':'PASS','contrasts':len(contrasts),
  'bootstrap_rows':len(bdf),'bootstrap_replicates_per_available_group':inf.REPS,'bootstrap_metrics':['log_loss','rps'],'block_lengths':[28,7,14,56],
  'bootstrap_modes':['fixed_competition','hierarchical'],'execution_wall_seconds':time.perf_counter()-started,'primary_artifacts_modified':False,'protocol_modified':False}
 (OUT/'analysis_summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
 print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
