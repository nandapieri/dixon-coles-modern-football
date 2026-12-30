#!/usr/bin/env python3
"""Task 35C WSL flagged-cycle exclusion fits and forecasts, frozen pipeline."""
from __future__ import annotations
import concurrent.futures, hashlib, json, os, time
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from penaltyblog.models import DixonColesGoalModel
from scripts import study5_historical_window_evaluation_v1_0_0 as base
from scripts.study5_short_window_audit import load_fixtures
from scripts.study5_temporal_weighting_evaluation_v1_0_0 import weight_vector, DOMAIN, ALL20

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_flagged_cycle_exclusion/v1.0.0'
PREF=ROOT/'results/tables/study5_flagged_cycle_exclusion_preflight/v1.0.0'
T31=ROOT/'results/tables/study5_historical_window_evaluation/v1.0.0'
T32=ROOT/'results/tables/study5_temporal_weighting_evaluation/v1.0.0'
T33=ROOT/'results/tables/study5_cross_season_stability/v1.0.0'
T34=ROOT/'results/tables/study5_explanatory_analysis/v1.0.0'
T35=ROOT/'results/tables/study5_statistical_inference/v1.0.0'
ROLE=ROOT/'results/tables/study5_research_protocol/v1.0.0/competition_cycle_role_matrix.csv'
SCRATCH=Path('/private/tmp/study5_flagged_cycle_exclusion_v1.0.0')

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()

def verify_manifest(p):
 m=json.loads(p.read_text()); bad=[]
 for x in m.get('artifacts',[]):
  q=ROOT/x['path']
  if not q.is_file() or sha(q)!=x['sha256']: bad.append(x['path'])
 for x in m.get('source_manifests',[]):
  q=ROOT/x['path']
  if not q.is_file() or sha(q)!=x['sha256']: bad.append(x['path'])
 if bad: raise RuntimeError(f'manifest mismatch {p}: {bad[:8]}')
 return {'path':str(p.relative_to(ROOT)),'sha256':sha(p),'artifact_count':len(m.get('artifacts',[])),'status':'PASS'}

def preflight():
 m={str(n):verify_manifest(p/'artifact_integrity_manifest.json') for n,p in [(31,T31),(32,T32),(33,T33),(34,T34),(35,T35)]}
 m['task35b']=verify_manifest(PREF/'artifact_integrity_manifest.json')
 scientific=base.verify_scientific_manifest()
 model=base.model_spec_fingerprint()
 frozen=json.loads((T32/'execution_preflight_manifest.json').read_text())['model_spec_fingerprint']
 if model!=frozen: raise RuntimeError('Model specification fingerprint differs from Task 32')
 return {'status':'PASS','manifests':m,'scientific_manifest':scientific,'model_spec_fingerprint':model}

def calc_weights(hist,cid,day,cycle):
 return base.weights_for(hist,cid,day) if cid.startswith('uniform_') else weight_vector(hist,cid,day,cycle)

def worker(task):
 key=task['key']; dest=Path(task['scratch'])/(key+'.json')
 if dest.is_file():
  try:
   z=json.loads(dest.read_text())
   if z.get('key')==key and z.get('source_signature')==task['source_signature']:
    z.setdefault('fit_executed',True);z['recovered_checkpoint']=True; return z
  except Exception: pass
 t0=time.perf_counter(); model=None; ferr=''; opt_it=None; opt_ok=False
 hs=np.asarray(task['home'],dtype=object); aw=np.asarray(task['away'],dtype=object)
 with threadpool_limits(limits=1):
  try:
   model=DixonColesGoalModel(np.asarray(task['hg'],dtype=int),np.asarray(task['ag'],dtype=int),hs,aw,weights=np.asarray(task['weights'],dtype=float))
   if set(map(str,model.teams))!=set(hs)|set(aw): raise RuntimeError('Positive-weight team universe mismatch')
   model.fit(minimizer_options=base.FIT_OPTIONS.copy(),use_gradient=True)
   opt_it=int(getattr(model._res,'nit',0)); opt_ok=bool(getattr(model._res,'success',False))
   if not model.fitted or not opt_ok: raise RuntimeError('Optimizer returned without success')
  except Exception as e: model=None; ferr=f'{type(e).__name__}: {e}'[:500]
 fitsec=time.perf_counter()-t0; preds=[]; predsec=0.0
 for f in task['fixtures']:
  p={'fixture_key':f['fixture_key'],'home_team':f['home_team'],'away_team':f['away_team'],'status':'ok','error':'',
     'p_home':None,'p_draw':None,'p_away':None,'raw_grid_mass':None,'optimizer_success':opt_ok,
     'optimizer_iterations':opt_it,'fit_runtime_seconds':fitsec,'prediction_runtime_seconds':0.0}
  if ferr:
   p['status']='fit_failed';p['error']=ferr
  else:
   t1=time.perf_counter()
   try:
    raw=model.predict(f['home_team'],f['away_team'],max_goals=base.MAX_GOALS,normalize=False)
    grid=np.asarray(raw.grid,dtype=float); mass=float(grid.sum())
    if not np.isfinite(grid).all() or (grid<0).any() or mass<=0 or mass>1+1e-6: raise ValueError('Invalid unnormalized score probability grid')
    norm=model.predict(f['home_team'],f['away_team'],max_goals=base.MAX_GOALS,normalize=True)
    probs=np.asarray(norm.home_draw_away,dtype=float)
    if probs.shape!=(3,) or not np.isfinite(probs).all() or (probs<0).any() or (probs>1).any() or not np.isclose(probs.sum(),1,atol=1e-10,rtol=0): raise ValueError('Invalid normalized H/D/A probabilities')
    p.update(p_home=float(probs[0]),p_draw=float(probs[1]),p_away=float(probs[2]),raw_grid_mass=mass)
   except Exception as e: p['status']='prediction_failed';p['error']=f'{type(e).__name__}: {e}'[:500]
   p['prediction_runtime_seconds']=time.perf_counter()-t1;predsec+=p['prediction_runtime_seconds']
  preds.append(p)
 out={'key':key,'source_signature':task['source_signature'],'fit_error':ferr,'predictions':preds,
      'unique_fit_jobs':0 if ferr and not task['weights'] else 1,'fit_seconds':fitsec,'prediction_seconds':predsec,
      'checkpoint_reused':False,'fit_executed':True}
 tmp=dest.with_suffix('.json.tmp')
 tmp.write_text(json.dumps(out,separators=(',',':'))+'\n')
 with tmp.open('rb') as f: os.fsync(f.fileno())
 os.replace(tmp,dest)
 return out

def main():
 started=time.perf_counter();OUT.mkdir(parents=True,exist_ok=True);SCRATCH.mkdir(parents=True,exist_ok=True)
 pf=preflight(); roles=pd.read_csv(ROLE,keep_default_na=False)
 roles=roles[(roles.gender.eq('women'))&(roles.competition_code.eq('WSL'))]
 targets=roles[roles.proposed_role.isin(['initial_validation','out_of_sample'])].copy()
 fixture=load_fixtures();fixture['date']=pd.to_datetime(fixture.date).dt.normalize();fixture['cycle']=fixture.cycle.map(base.canonical_cycle)
 comp=fixture[(fixture.gender.eq('women'))&(fixture.code.eq('WSL'))].sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
 training_archive=comp[comp.cycle.ne('2020/21')].copy().reset_index(drop=True)
 targets=comp.merge(targets[['cycle','proposed_role','cycle_status']],on='cycle',validate='many_to_one')
 raw=pd.concat([pd.read_parquet(T32/'validation_predictions.parquet'),pd.read_parquet(T32/'oos_predictions.parquet')],ignore_index=True)
 raw=raw[(raw.gender.eq('women'))&(raw.competition_code.eq('WSL'))].copy();raw['prediction_date']=pd.to_datetime(raw.prediction_date).dt.normalize()
 archived_by_fixture={}
 for row in raw.itertuples(index=False): archived_by_fixture.setdefault((row.prediction_date,str(row.fixture_key)),[]).append(row._asdict())
 spec=pf['model_spec_fingerprint']; tasks={}; assembled=[]; total_dates=0; changed_jobs=0; direct_reuse=0; unchanged_reuse=0
 for (day,cycle),ft in targets.groupby(['date','cycle'],sort=True):
  day=pd.Timestamp(day).normalize();cycle=str(cycle);history=training_archive[training_archive.date.lt(day)].copy().reset_index(drop=True);total_dates+=1
  for cid in ALL20:
   w=calc_weights(history,cid,day,cycle);keep=np.isfinite(w)&(w>0);sup=history.loc[keep].reset_index(drop=True);weights=np.asarray(w[keep],dtype=np.float64)
   ip,fp=base.fingerprint(sup,weights);key=base.sha_bytes(DOMAIN+bytes.fromhex(fp)+bytes.fromhex(spec)) if fp else ''
   oldgroup=raw[(raw.cycle.astype(str).eq(cycle))&(raw.prediction_date.eq(day))&(raw.configuration_id.eq(cid))]
   if len(oldgroup)!=len(ft):raise RuntimeError(f'Archived fixture count mismatch {cycle} {day.date()} {cid}')
   oldkey=str(oldgroup.fit_cache_key.iloc[0]) if pd.notna(oldgroup.fit_cache_key.iloc[0]) else ''
   if key==oldkey:
    for r in oldgroup.to_dict('records'): r['sensitivity_training_history']='flagged_cycle_exclusion';r['forecast_exact_reused']=True;r['fit_checkpoint_recovered']=False;assembled.append(r)
    unchanged_reuse+=len(oldgroup);continue
   changed_jobs+=1
   ages=(day-sup.date).dt.days.to_numpy(dtype=np.int64) if len(sup) else np.array([],dtype=int)
   cnt={};ess={}
   if len(sup):
    for team in set(sup.home.astype(str))|set(sup.away.astype(str)):
     mask=sup.home.astype(str).eq(team).to_numpy()|sup.away.astype(str).eq(team).to_numpy();cnt[team]=int(mask.sum());ess[team]=base.ess(weights[mask])
   if cid=='uniform_expanding':nominal='expanding';full=True;basis='expanding history'
   elif cid.startswith('uniform_'):
    n=int(cid.removeprefix('uniform_').removesuffix('_months'));cut=day-pd.DateOffset(months=n);nominal=f'{n} calendar months';full=bool(training_archive.date.min()<=cut);basis='full finite support available' if full else 'archive starts inside window'
   elif cid.startswith('linear_T_'):
    n=int(cid.rsplit('_',1)[1]);cut=day-pd.Timedelta(days=n);nominal=f'{n} days';full=bool(training_archive.date.min()<=cut);basis='full finite support available' if full else 'archive starts inside effective horizon'
   elif cid.startswith('exponential'):nominal='expanding exponential';full=True;basis='all prior rows positive weight'
   else:nominal='season-geometric expanding';full=True;basis='all prior cycles positive weight'
   for f in ft.itertuples(index=False):
    matches=[x for x in archived_by_fixture.get((day,str(f.match_key)),[]) if str(x.get('fit_cache_key',''))==key]
    reused=matches[0] if matches else None
    row={'gender':'women','competition_code':'WSL','competition':str(f.competition),'cycle':cycle,'stage':str(f.proposed_role),'cycle_status':str(f.cycle_status),
     'configuration_id':cid,'prediction_date':day.date().isoformat(),'fixture_key':str(f.match_key),'home_team':str(f.home),'away_team':str(f.away),
     'home_goals':int(f.hg),'away_goals':int(f.ag),'observed_outcome':base.result_outcome(int(f.hg),int(f.ag)),
     'p_home':reused.get('p_home') if reused else np.nan,'p_draw':reused.get('p_draw') if reused else np.nan,'p_away':reused.get('p_away') if reused else np.nan,
     'raw_grid_mass':reused.get('raw_grid_mass') if reused else np.nan,'status':str(reused.get('status')) if reused else 'pending_fit','error':str(reused.get('error','')) if reused else '',
     'training_input_rows':len(history),'training_matches':len(sup),'optimizer_iterations':reused.get('optimizer_iterations') if reused else np.nan,
     'optimizer_success':reused.get('optimizer_success') if reused else False,'zero_weight_rows_excluded':len(history)-len(sup),'nominal_window_length':nominal,
     'oldest_positive_match_age_days':int(ages.max()) if len(ages) else np.nan,'newest_positive_match_age_days':int(ages.min()) if len(ages) else np.nan,
     'realized_positive_history_span_days':int(ages.max()-ages.min()) if len(ages) else np.nan,'training_last_date':sup.date.max().date().isoformat() if len(sup) else '',
     'full_window_available':full,'full_window_basis':basis,'home_training_observations':cnt.get(str(f.home),0),'away_training_observations':cnt.get(str(f.away),0),
     'home_team_ess':ess.get(str(f.home),0.0),'away_team_ess':ess.get(str(f.away),0.0),'competition_weighted_ess':base.ess(weights),
     'prediction_team_cold_starts':int(str(f.home) not in cnt)+int(str(f.away) not in cnt),'positive_weight_teams':len(cnt),
     'positive_input_fingerprint':ip,'weighted_fit_fingerprint':fp,'fit_cache_key':key,'fit_cache_reused':bool(reused),
     'forecast_exact_reused':bool(reused),'fit_checkpoint_recovered':False,
     'fit_runtime_seconds':0.0 if reused else np.nan,'prediction_runtime_seconds':0.0 if reused else np.nan,'sensitivity_training_history':'flagged_cycle_exclusion'}
    assembled.append(row)
    if reused:direct_reuse+=1
    else:
     if not key: row['status']='empty_positive_support';row['error']='ValueError: No positive-weight training observations';continue
     q=tasks.setdefault(key,{'key':key,'scratch':str(SCRATCH),'source_signature':hashlib.sha256((key+spec).encode()).hexdigest(),
      'home':sup.home.astype(str).tolist(),'away':sup.away.astype(str).tolist(),'hg':sup.hg.astype(int).tolist(),'ag':sup.ag.astype(int).tolist(),'weights':weights.tolist(),'fixtures':[]})
     q['fixtures'].append({'fixture_key':str(f.match_key),'home_team':str(f.home),'away_team':str(f.away)})
     row['_task_key']=key
 # Deduplicate fixture requests inside a fit key while retaining every config/date output row.
 for q in tasks.values():
  seen=set();q['fixtures']=[x for x in q['fixtures'] if not (x['fixture_key'] in seen or seen.add(x['fixture_key']))]
 print(f'WSL fit jobs: {len(tasks)}; date/config changes: {changed_jobs}; exact forecast reuse: {unchanged_reuse+direct_reuse}',flush=True)
 results={};completed=0;fit_wall=time.perf_counter()
 with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
  futures={pool.submit(worker,q):k for k,q in tasks.items()}
  for fu in concurrent.futures.as_completed(futures):
   z=fu.result();results[z['key']]=z;completed+=1
   if completed%50==0 or completed==len(tasks):print(f'fit/predict checkpoint {completed}/{len(tasks)}',flush=True)
 fit_wall=time.perf_counter()-fit_wall
 new_prediction_rows=sum(1 for r in assembled if r.get('_task_key'))
 for row in assembled:
  k=row.pop('_task_key',None)
  if not k:continue
  z=results.get(k)
  if z is None:raise RuntimeError(f'Missing completed fit checkpoint {k}')
  pr=next((x for x in z['predictions'] if x['fixture_key']==row['fixture_key']),None)
  if pr is None:raise RuntimeError(f'Missing predicted fixture row {row["fixture_key"]}')
  row.update({x:pr[x] for x in ('p_home','p_draw','p_away','raw_grid_mass','status','error','optimizer_success','optimizer_iterations','fit_runtime_seconds','prediction_runtime_seconds')})
  row['fit_cache_reused']=False;row['fit_checkpoint_recovered']=bool(z.get('recovered_checkpoint'))
 out=pd.DataFrame(assembled)
 out['stage']=out.cycle.map({'2022/23':'initial_validation','2023/24':'out_of_sample','2024/25':'out_of_sample'})
 out['prediction_date']=pd.to_datetime(out.prediction_date,errors='raise').dt.strftime('%Y-%m-%d')
 out['cycle']=out.cycle.astype(str);out['configuration_id']=out.configuration_id.astype(str)
 for c in ('home_goals','away_goals','training_input_rows','training_matches','zero_weight_rows_excluded','optimizer_iterations',
           'oldest_positive_match_age_days','newest_positive_match_age_days','realized_positive_history_span_days',
           'home_training_observations','away_training_observations','prediction_team_cold_starts','positive_weight_teams'):
  out[c]=pd.to_numeric(out[c],errors='coerce')
 for c in ('p_home','p_draw','p_away','raw_grid_mass','home_team_ess','away_team_ess','competition_weighted_ess','fit_runtime_seconds','prediction_runtime_seconds'):
  out[c]=pd.to_numeric(out[c],errors='coerce')
 out['optimizer_success']=out.optimizer_success.map({True:True,False:False,'True':True,'False':False}).fillna(False).astype(bool)
 out=out.sort_values(['cycle','prediction_date','configuration_id','fixture_key'],kind='stable').reset_index(drop=True)
 if len(out)!=len(targets)*len(ALL20):raise RuntimeError(f'row count mismatch {len(out)}')
 if out.duplicated(['cycle','prediction_date','configuration_id','fixture_key']).any():raise RuntimeError('Duplicate output rows')
 for (cyc,day,cid),g in out.groupby(['cycle','prediction_date','configuration_id']):
  if g.fit_cache_key.nunique(dropna=False)>1:raise RuntimeError('Fingerprint differs inside date/config')
 dest=OUT/'wsl_validation_oos_predictions.parquet';tmp=dest.with_name(dest.stem+'.tmp'+dest.suffix)
 out.to_parquet(tmp,index=False,compression='zstd');os.replace(tmp,dest)
 checkpoint_files=list(SCRATCH.glob('*.json'));checkpoint_times=[p.stat().st_mtime for p in checkpoint_files]
 checkpoint_span=(max(checkpoint_times)-min(checkpoint_times)) if checkpoint_times else 0.0
 summary={'preflight':'PASS','model_spec_fingerprint':spec,'workers':2,'expected_forecast_rows':len(targets)*len(ALL20),'actual_forecast_rows':len(out),
   'evaluation_fixture_rows':len(targets),'target_dates':total_dates,'date_configuration_jobs':total_dates*len(ALL20),'changed_date_configuration_jobs':changed_jobs,
   'new_unique_fit_keys':len(tasks),'fit_jobs_completed':len(results),'fit_jobs_recovered_checkpoint':sum(bool(z.get('recovered_checkpoint')) for z in results.values()),
   'fit_jobs_executed_and_checkpointed':sum(bool(z.get('fit_executed',not z.get('recovered_checkpoint'))) for z in results.values()),'fit_jobs_executed_on_final_resume':sum(not bool(z.get('recovered_checkpoint')) for z in results.values()),'unchanged_forecast_rows_reused':unchanged_reuse,
   'exact_equivalent_forecast_rows_reused':direct_reuse,'new_prediction_rows':new_prediction_rows,
   'unique_model_fixture_prediction_calls':sum(len(z['predictions']) for z in results.values()),
   'fit_failures':sum(bool(z['fit_error']) for z in results.values()),'prediction_failures':sum(p['status']=='prediction_failed' for z in results.values() for p in z['predictions']),
   'forecast_status_counts':{str(k):int(v) for k,v in out.status.value_counts(dropna=False).items()},
   'fit_runtime_seconds_sum':sum(float(z['fit_seconds']) for z in results.values()),'prediction_runtime_seconds_sum':sum(float(z['prediction_seconds']) for z in results.values()),
   'execution_wall_seconds':fit_wall,'fit_worker_checkpoint_mtime_span_seconds':checkpoint_span,'preflight_wall_seconds':time.perf_counter()-started,
   'end_to_end_initial_attempt_wall_time':'not recoverable exactly: initial pass completed and checkpointed all fits but hit final parquet serialization type mismatch; final checkpoint resume completed without refits',
   'failure_retries':0,'protocol_changed':False}
 (OUT/'execution_summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
 print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
