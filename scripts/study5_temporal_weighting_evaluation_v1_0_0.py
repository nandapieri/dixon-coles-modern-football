"""Study 5 Experiment B: frozen temporal weighting evaluation (protocol v1.0.0)."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import tempfile
import time
from xml.sax.saxutils import escape
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

for _key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key] = '1'
_mpl_cache=Path(tempfile.gettempdir())/'study5_mpl_cache'
_mpl_cache.mkdir(parents=True,exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR',str(_mpl_cache))

import nbformat
import numpy as np
import pandas as pd
import penaltyblog
from penaltyblog.models import DixonColesGoalModel
from threadpoolctl import threadpool_limits

from scripts import study5_historical_window_evaluation_v1_0_0 as base
from scripts.study5_short_window_audit import load_fixtures

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_temporal_weighting_evaluation/v1.0.0'
FIG=ROOT/'results/figures/study5_temporal_weighting_evaluation_v1.0.0'
TASK31=ROOT/'results/tables/study5_historical_window_evaluation/v1.0.0'
CONFIG=json.loads((ROOT/'config/study5_protocol_v1.0.0.json').read_text())
EXP=[f'exponential_xi_{x:g}' for x in CONFIG['configurations']['exponential_xi_per_day']]
LIN=[f'linear_T_{x}' for x in CONFIG['configurations']['linear_T_days']]
SEA=[f'season_gamma_{x:g}' for x in CONFIG['configurations']['season_geometric_gamma']]
NONUNIFORM=EXP+LIN+SEA
UNIFORM=[f'uniform_{n}_months' for n in (3,6,12,18,24,36)]+['uniform_expanding']
ALL20=UNIFORM+NONUNIFORM
FAMILIES={
    'best_positive_exponential':EXP,
    'best_linear_horizon':LIN,
    'best_season_geometric':SEA,
    'best_overall_expanding_weight':['uniform_expanding']+NONUNIFORM,
}
TIE_ORDERS={
    'best_positive_exponential':EXP,
    'best_linear_horizon':list(reversed(LIN)),
    'best_season_geometric':list(reversed(SEA)),
    'best_overall_expanding_weight':['uniform_expanding']+NONUNIFORM,
}
DOMAIN=b'dixon-coles-study5-fit-cache-v1.0.0\n'
# Stable signature of the exact source that generated the first successful validation
# checkpoints. Reporting/serialization fixes can resume them without repeating fits.
CHECKPOINT_EXECUTION_SIGNATURE_SHA256='6030df924b46ae02a88fdc44629c4b3816a86f00e1de1426f5db0b12f2551386'


def sha(path:Path)->str:
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def atomic_json(path:Path,payload:dict)->None:
    path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(payload,f,indent=2,sort_keys=True); f.write('\n'); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)


def atomic_parquet(df:pd.DataFrame,path:Path)->None:
    path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_name(path.stem+'.tmp'+path.suffix)
    df=df.copy()
    numeric=('home_goals','away_goals','p_home','p_draw','p_away','raw_grid_mass','training_input_rows','training_matches',
        'optimizer_iterations','zero_weight_rows_excluded','oldest_positive_match_age_days','newest_positive_match_age_days',
        'realized_positive_history_span_days','home_training_observations','away_training_observations','home_team_ess',
        'away_team_ess','competition_weighted_ess','prediction_team_cold_starts','positive_weight_teams',
        'fit_runtime_seconds','prediction_runtime_seconds')
    for col in numeric:
        if col in df: df[col]=pd.to_numeric(df[col],errors='coerce')
    for col in ('optimizer_success','full_window_available','fit_cache_reused'):
        if col in df and df[col].dtype=='object':
            df[col]=df[col].map({'True':True,'False':False,True:True,False:False}).astype('boolean')
    df.to_parquet(tmp,index=False,compression='zstd')
    with tmp.open('rb') as f: os.fsync(f.fileno())
    os.replace(tmp,path)


def verify_task31_artifacts()->dict:
    p=TASK31/'artifact_integrity_manifest.json'; manifest=json.loads(p.read_text())
    errors=[]; count=0
    for row in manifest['artifacts']:
        q=ROOT/row['path']
        if not q.is_file(): errors.append({'path':row['path'],'actual':'missing'}); continue
        actual=sha(q)
        if actual!=row['sha256']: errors.append({'path':row['path'],'expected':row['sha256'],'actual':actual})
        else: count+=1
    if errors: raise RuntimeError('Task 31 artifact integrity failure: '+json.dumps(errors[:10]))
    return {'status':'PASS','manifest_sha256':sha(p),'artifact_count':len(manifest['artifacts']),'verified':count}


def cycle_start(cycle:str)->int:
    value=base.canonical_cycle(str(cycle))
    try: return int(value[:4])
    except Exception as exc: raise ValueError(f'Unparseable competition cycle {cycle!r}') from exc


def weight_vector(history:pd.DataFrame,cid:str,day:pd.Timestamp,target_cycle:str)->np.ndarray:
    age=(pd.Timestamp(day).normalize()-history.date).dt.days.to_numpy(dtype=np.int64)
    if (age<=0).any(): raise RuntimeError('Training history contains same-day or future observations')
    if cid.startswith('exponential_xi_'):
        xi=float(cid.removeprefix('exponential_xi_'))
        return np.exp(-xi*age.astype(np.float64))
    if cid.startswith('linear_T_'):
        horizon=int(cid.removeprefix('linear_T_'))
        return np.maximum(0.0,1.0-age.astype(np.float64)/horizon)
    if cid.startswith('season_gamma_'):
        gamma=float(cid.removeprefix('season_gamma_'))
        target_year=cycle_start(target_cycle)
        history_year=np.array([cycle_start(x) for x in history.cycle],dtype=np.int64)
        cycle_age=target_year-history_year
        if (cycle_age<0).any(): raise RuntimeError(f'Future cycle in training history for target {target_cycle}')
        return np.power(gamma,cycle_age.astype(np.float64))
    raise KeyError(cid)


def execute_competition(task:dict)->dict:
    comp=task['competition_data'].sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
    targets=task['target_data'].sort_values(['date','match_key'],kind='stable')
    cfgs=task['config_ids']; fp_rows=task['fingerprint_rows']; full_start=comp.date.min()
    fit_cache=OrderedDict(); pred_cache=OrderedDict(); cache_limit=96
    records=[]; fit_requests=0; fits=0; fit_reuse=0; pred_reuse=0; fit_seconds=0.0; pred_seconds=0.0
    for day,fixtures_today in targets.groupby('date',sort=True):
        day=pd.Timestamp(day).normalize(); hist=comp[comp.date.lt(day)].copy().reset_index(drop=True)
        cycles=fixtures_today.cycle.astype(str).unique()
        if len(cycles)!=1: raise RuntimeError(f'Multiple competition cycles on {task["code"]} {day}: {cycles}')
        target_cycle=cycles[0]
        for cid in cfgs:
            raw_w=weight_vector(hist,cid,day,target_cycle)
            keep=np.isfinite(raw_w)&(raw_w>0)
            supported=hist.loc[keep].copy().reset_index(drop=True); weights=np.asarray(raw_w[keep],dtype=np.float64)
            ip,fp=base.fingerprint(supported,weights)
            meta=fp_rows.get((cid,day.date().isoformat()))
            if meta is None: raise RuntimeError(f'Missing frozen fingerprint row {task["code"]} {day} {cid}')
            if fp!=meta['weighted_fit_fingerprint'] or ip!=meta['positive_input_fingerprint']:
                raise RuntimeError(f'Frozen training fingerprint mismatch {task["code"]} {day} {cid}: {fp} != {meta["weighted_fit_fingerprint"]}')
            key=base.sha_bytes(DOMAIN+bytes.fromhex(fp)+bytes.fromhex(task['model_spec_fingerprint'])) if fp else ''
            fit_requests+=1
            if key and key in fit_cache:
                model,fit_error,fit_runtime,opt_iterations,opt_success=fit_cache.pop(key)
                fit_cache[key]=(model,fit_error,fit_runtime,opt_iterations,opt_success); fit_reuse+=1; reused=True
            else:
                model=None; fit_error=''; opt_iterations=np.nan; opt_success=False; t0=time.perf_counter(); fit_runtime=0.0; reused=False
                if not len(supported): fit_error='ValueError: No positive-weight training observations'
                else:
                    try:
                        with threadpool_limits(limits=1):
                            model=DixonColesGoalModel(supported.hg.astype(int).to_numpy(),supported.ag.astype(int).to_numpy(),
                                supported.home.astype(str).to_numpy(),supported.away.astype(str).to_numpy(),weights=weights)
                            expected=set(supported.home.astype(str))|set(supported.away.astype(str))
                            if set(map(str,model.teams))!=expected: raise RuntimeError('Positive-weight team universe mismatch')
                            model.fit(minimizer_options=base.FIT_OPTIONS.copy(),use_gradient=True)
                            opt_iterations=int(getattr(model._res,'nit',0)); opt_success=bool(getattr(model._res,'success',False))
                            if not model.fitted or not opt_success: raise RuntimeError('Optimizer returned without success')
                    except Exception as exc: model=None; fit_error=f'{type(exc).__name__}: {exc}'[:500]
                fit_runtime=time.perf_counter()-t0; fit_seconds+=fit_runtime
                if len(supported): fits+=1
                if key:
                    fit_cache[key]=(model,fit_error,fit_runtime,opt_iterations,opt_success)
                    if len(fit_cache)>cache_limit: fit_cache.popitem(last=False)
            ages=(day-supported.date).dt.days.to_numpy(dtype=np.int64) if len(supported) else np.array([],dtype=int)
            counts={}; team_ess={}
            if len(supported):
                hs=supported.home.astype(str); aw=supported.away.astype(str)
                for team in set(hs)|set(aw):
                    mask=hs.eq(team).to_numpy()|aw.eq(team).to_numpy()
                    counts[team]=int(mask.sum()); team_ess[team]=base.ess(weights[mask])
            comp_ess=base.ess(weights)
            if cid.startswith('exponential_xi_'):
                nominal=f"expanding archive (xi={cid.rsplit('_',1)[-1]}/day)"; full=True; basis='expanding archive; all weights positive'
            elif cid.startswith('linear_T_'):
                horizon=int(cid.rsplit('_',1)[-1]); cutoff=day-pd.Timedelta(days=horizon)
                nominal=f'{horizon} days effective horizon'; full=bool(full_start<=cutoff); basis='full finite support available' if full else 'archive starts inside effective horizon'
            else:
                nominal=f"expanding archive (gamma={cid.rsplit('_',1)[-1]}/cycle)"; full=True; basis='expanding archive; all prior cycles have positive weights'
            for f in fixtures_today.itertuples(index=False):
                home=str(f.home); away=str(f.away); pkey=(key,home,away) if key else None
                if fit_error:
                    status='empty_positive_support' if not len(supported) else 'fit_failed'; err=fit_error
                    ph=pdn=pa=mass=np.nan; pred_runtime=0.0
                elif pkey in pred_cache:
                    ph,pdn,pa,mass,err,status,pred_runtime=pred_cache.pop(pkey)
                    pred_cache[pkey]=(ph,pdn,pa,mass,err,status,pred_runtime); pred_reuse+=1
                else:
                    t1=time.perf_counter(); err=''; status='ok'; ph=pdn=pa=mass=np.nan
                    try:
                        raw=model.predict(home,away,max_goals=base.MAX_GOALS,normalize=False)
                        grid=np.asarray(raw.grid,dtype=float); mass=float(grid.sum())
                        if not np.isfinite(grid).all() or (grid<0).any() or mass<=0 or mass>1+1e-6:
                            raise ValueError('Invalid unnormalized score probability grid')
                        pred=model.predict(home,away,max_goals=base.MAX_GOALS,normalize=True)
                        probs=np.asarray(pred.home_draw_away,dtype=float)
                        if probs.shape!=(3,) or not np.isfinite(probs).all() or (probs<0).any() or (probs>1).any() or not np.isclose(probs.sum(),1,atol=1e-10,rtol=0):
                            raise ValueError('Invalid normalized H/D/A probabilities')
                        ph,pdn,pa=map(float,probs)
                    except Exception as exc: status='prediction_failed'; err=f'{type(exc).__name__}: {exc}'[:500]
                    pred_runtime=time.perf_counter()-t1; pred_seconds+=pred_runtime
                    if pkey:
                        pred_cache[pkey]=(ph,pdn,pa,mass,err,status,pred_runtime)
                        if len(pred_cache)>50000: pred_cache.popitem(last=False)
                row=dict(gender=f.gender,competition_code=f.code,competition=f.competition,cycle=str(f.cycle),
                    stage=task['stage'],cycle_status=task['cycle_status'].get(str(f.cycle),''),configuration_id=cid,
                    prediction_date=day.date().isoformat(),fixture_key=str(f.match_key),home_team=home,away_team=away,
                    home_goals=int(f.hg),away_goals=int(f.ag),observed_outcome=base.result_outcome(int(f.hg),int(f.ag)),
                    p_home=ph,p_draw=pdn,p_away=pa,raw_grid_mass=mass,status=status,error=err,
                    training_input_rows=len(hist),training_matches=len(supported),optimizer_iterations=opt_iterations,
                    optimizer_success=opt_success,zero_weight_rows_excluded=len(hist)-len(supported),nominal_window_length=nominal,
                    oldest_positive_match_age_days=int(ages.max()) if len(ages) else np.nan,
                    newest_positive_match_age_days=int(ages.min()) if len(ages) else np.nan,
                    realized_positive_history_span_days=int(ages.max()-ages.min()) if len(ages) else np.nan,
                    training_last_date=supported.date.max().date().isoformat() if len(supported) else '',
                    full_window_available=full,full_window_basis=basis,
                    home_training_observations=counts.get(home,0),away_training_observations=counts.get(away,0),
                    home_team_ess=team_ess.get(home,0.0),away_team_ess=team_ess.get(away,0.0),
                    competition_weighted_ess=comp_ess,prediction_team_cold_starts=int(home not in counts)+int(away not in counts),
                    positive_weight_teams=len(counts),positive_input_fingerprint=ip,weighted_fit_fingerprint=fp,
                    fit_cache_key=key,fit_cache_reused=reused,fit_runtime_seconds=fit_runtime,prediction_runtime_seconds=pred_runtime)
                records.append(row)
    frame=pd.DataFrame(records)
    if len(frame)!=len(targets)*len(cfgs): raise RuntimeError(f'Forecast row conservation failed for {task["code"]} {task["stage"]}')
    if ((pd.to_datetime(frame.training_last_date,errors='coerce')>=pd.to_datetime(frame.prediction_date,errors='raise')) & frame.training_last_date.ne('')).any():
        raise RuntimeError('Chronological integrity failure: same-day/future training row')
    destination=Path(task['output_file']); base.atomic_csv(frame,destination)
    return {'stage':task['stage'],'gender':task['gender'],'competition_code':task['code'],'forecast_rows':len(frame),
        'fit_requests':fit_requests,'unique_fit_jobs':fits,'fit_cache_reuse_hits':fit_reuse,
        'prediction_cache_reuse_hits':pred_reuse,'fit_runtime_seconds':fit_seconds,'prediction_runtime_seconds':pred_seconds}


def make_cycle_audit(fixtures:pd.DataFrame,roles:pd.DataFrame)->pd.DataFrame:
    out=[]
    target=roles[roles.proposed_role.isin(['initial_validation','out_of_sample'])]
    for (gender,code),r in target.groupby(['gender','competition_code'],sort=True):
        d=fixtures[(fixtures.gender==gender)&(fixtures.code==code)]
        historical=sorted(d.cycle.astype(str).unique(),key=cycle_start)
        for cyc in sorted(r.cycle.astype(str).unique(),key=cycle_start):
            py=cycle_start(cyc)
            for hist in historical:
                hy=cycle_start(hist)
                if hy>py: continue
                age=py-hy
                out.append(dict(gender=gender,competition_code=code,competition=str(d.competition.iloc[0]),
                    prediction_cycle=cyc,history_cycle=hist,prediction_cycle_start_year=py,
                    history_cycle_start_year=hy,cycle_age=age,intervening_calendar_cycles=max(age-1,0),
                    skipped_cycle_case=age>1,weight_note='gamma ** start_year_difference; gaps remain uncompressed'))
    audit=pd.DataFrame(out)
    if audit.empty or audit.cycle_age.lt(0).any(): raise RuntimeError('Season-geometric cycle-distance audit failed')
    if not audit.loc[audit.skipped_cycle_case,'cycle_age'].gt(1).all(): raise RuntimeError('Skipped cycle distance was compressed')
    return audit


def build_tasks(stage:str,roles:pd.DataFrame,fixtures:pd.DataFrame,fp_map:dict,model_fp:str,scratch:Path)->list[dict]:
    selected=roles[roles.proposed_role.eq('initial_validation' if stage=='validation' else 'out_of_sample')]
    jobs=[]
    for (gender,code),rg in selected.groupby(['gender','competition_code'],sort=True):
        comp=fixtures[(fixtures.gender==gender)&(fixtures.code==code)].sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
        cycles=set(rg.cycle)
        target=fixtures[(fixtures.gender==gender)&(fixtures.code==code)&fixtures.cycle.isin(cycles)].copy()
        status={str(r.cycle):str(r.cycle_status) for r in rg.itertuples(index=False)}
        frows={(cid,day):fp_map[(gender,code,day,cid)] for cid in NONUNIFORM
               for day in target.date.drop_duplicates().map(lambda x:pd.Timestamp(x).date().isoformat())}
        jobs.append(dict(stage=stage,gender=gender,code=code,competition_data=comp,target_data=target,
            cycle_status=status,config_ids=NONUNIFORM,fingerprint_rows=frows,model_spec_fingerprint=model_fp,
            output_file=str(scratch/f'{stage}_{code}.csv')))
    return jobs


def task_signature(job:dict,manifest_hash:str,script_hash:str)->str:
    payload='|'.join([manifest_hash,script_hash,job['stage'],job['gender'],job['code'],job['model_spec_fingerprint'],
        ','.join(NONUNIFORM),str(len(job['target_data']))])
    return hashlib.sha256(payload.encode()).hexdigest()


def run_stage(stage:str,jobs:list[dict],manifest_hash:str,script_hash:str)->tuple[pd.DataFrame,dict]:
    missing=[]; sidecars={}
    for job in jobs:
        p=Path(job['output_file']); side=p.with_suffix('.json'); sig=task_signature(job,manifest_hash,script_hash)
        valid=False
        if p.is_file() and side.is_file():
            old=json.loads(side.read_text()); valid=old.get('task_signature')==sig and old.get('file_sha256')==sha(p)
        if not valid: job['task_signature']=sig; missing.append(job)
        else: sidecars[job['code']]=json.loads(side.read_text())
    t0=time.perf_counter()
    if missing:
        with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
            futures={pool.submit(execute_competition,j):j for j in missing}
            for i,future in enumerate(concurrent.futures.as_completed(futures),1):
                job=futures[future]; result=future.result(); result['task_signature']=job['task_signature']
                result['file_sha256']=sha(Path(job['output_file'])); atomic_json(Path(job['output_file']).with_suffix('.json'),result)
                sidecars[job['code']]=result
                print(f'{stage}: {i}/{len(missing)} new atomic checkpoints complete ({job["code"]})',flush=True)
    string_cols={c:'string' for c in ('gender','competition_code','competition','cycle','stage','cycle_status',
        'configuration_id','prediction_date','fixture_key','home_team','away_team','observed_outcome','status','error',
        'nominal_window_length','full_window_basis','training_last_date','positive_input_fingerprint',
        'weighted_fit_fingerprint','fit_cache_key')}
    frames=[pd.read_csv(j['output_file'],keep_default_na=False,dtype=string_cols,low_memory=False) for j in jobs]
    frame=pd.concat(frames,ignore_index=True) if frames else pd.DataFrame()
    numeric=('home_goals','away_goals','p_home','p_draw','p_away','raw_grid_mass','training_input_rows','training_matches',
        'optimizer_iterations','zero_weight_rows_excluded','oldest_positive_match_age_days','newest_positive_match_age_days',
        'realized_positive_history_span_days','home_training_observations','away_training_observations','home_team_ess',
        'away_team_ess','competition_weighted_ess','prediction_team_cold_starts','positive_weight_teams',
        'fit_runtime_seconds','prediction_runtime_seconds')
    for col in numeric:
        if col in frame: frame[col]=pd.to_numeric(frame[col],errors='coerce')
    summary={'stage':stage,'competition_checkpoints':len(jobs),'resumed_checkpoints':len(jobs)-len(missing),
        'forecast_rows':len(frame),'expected_nonuniform_rows':sum(len(j['target_data'])*len(NONUNIFORM) for j in jobs),
        'fit_requests':sum(int(x.get('fit_requests',0)) for x in sidecars.values()),
        'unique_fit_jobs':sum(int(x.get('unique_fit_jobs',0)) for x in sidecars.values()),
        'fit_cache_reuse_hits':sum(int(x.get('fit_cache_reuse_hits',0)) for x in sidecars.values()),
        'prediction_cache_reuse_hits':sum(int(x.get('prediction_cache_reuse_hits',0)) for x in sidecars.values()),
        'fit_runtime_seconds':sum(float(x.get('fit_runtime_seconds',0)) for x in sidecars.values()),
        'prediction_runtime_seconds':sum(float(x.get('prediction_runtime_seconds',0)) for x in sidecars.values()),
        'stage_wall_seconds':time.perf_counter()-t0}
    if len(frame)!=summary['expected_nonuniform_rows']: raise RuntimeError(f'{stage} checkpoint row count mismatch')
    return frame,summary


def make_selection(validation:pd.DataFrame)->pd.DataFrame:
    scored=base.fixture_metric_arrays(validation); rows=[]; adequacy=CONFIG['selection']
    minimum=int(adequacy['primary_minimum_successful_common_fixtures']); sens=int(adequacy['selection_sensitivity_minimum_successful_common_fixtures'])
    fraction=float(adequacy['minimum_successful_fraction_of_validation_cycle']); tol=float(adequacy['log_loss_tie_tolerance'])
    for (gender,code,comp),v in validation.groupby(['gender','competition_code','competition'],sort=True):
        m=scored[(scored.gender==gender)&(scored.competition_code==code)]
        candidate_n=int(v.fixture_key.nunique())
        for strategy,candidates in FAMILIES.items():
            wide=m.pivot(index='fixture_key',columns='configuration_id',values='log_loss_case')
            common=wide.dropna(subset=candidates) if all(c in wide.columns for c in candidates) else wide.iloc[0:0]
            n=len(common); rate=n/candidate_n if candidate_n else 0.0
            eligible=n>=minimum and rate>=fraction
            means={cid:float(common[cid].mean()) for cid in candidates} if eligible else {}
            chosen=''; status='unavailable_40_80'; best_ll=np.nan; selected_ess=np.nan; tied=[]
            if eligible and means:
                best_ll=min(means.values()); tied=[cid for cid,val in means.items() if abs(val-best_ll)<=tol]
                if strategy=='best_overall_expanding_weight' and len(tied)>1:
                    ess_by={}
                    fixture_ess=m[m.fixture_key.isin(common.index)].drop_duplicates(['fixture_key','configuration_id'])
                    for cid in tied:
                        e=fixture_ess[fixture_ess.configuration_id.eq(cid)].competition_weighted_ess
                        ess_by[cid]=float(e.mean()) if len(e) else -math.inf
                    maxess=max(ess_by.values()); tied=[cid for cid in tied if ess_by[cid]==maxess]
                    selected_ess=maxess
                order=TIE_ORDERS[strategy]; chosen=next((cid for cid in order if cid in tied),sorted(tied)[0])
                if strategy!='best_overall_expanding_weight':
                    e=m[(m.configuration_id==chosen)&m.fixture_key.isin(common.index)].competition_weighted_ess
                    selected_ess=float(e.mean()) if len(e) else np.nan
                status='selected'
            rows.append(dict(gender=gender,competition_code=code,competition=comp,selection_strategy=strategy,
                validation_cycle=str(v.cycle.iloc[0]),candidate_validation_fixtures=candidate_n,
                candidate_configurations=';'.join(candidates),successful_common_fixtures=n,
                successful_common_fraction=rate,adequacy_fixtures_required=minimum,
                adequacy_fraction_required=fraction,selection_status=status,selected_configuration=chosen,
                selected_validation_log_loss=best_ll if chosen else np.nan,selected_mean_competition_ess=selected_ess,
                tie_tolerance=tol,tied_configurations=';'.join(tied),
                sensitivity_100_status=('selected_100' if chosen and n>=sens and rate>=fraction else
                    ('unavailable_100' if chosen else status)),sensitivity_100_configuration=chosen if chosen and n>=sens and rate>=fraction else ''))
    return pd.DataFrame(rows).sort_values(['selection_strategy','gender','competition_code']).reset_index(drop=True)


def agg_score(scored:pd.DataFrame,configs:list[str],cohort:str)->pd.DataFrame:
    rows=[]
    for gender,g in scored.groupby('gender',sort=True):
        wide=g.pivot(index=['competition_code','competition','cycle','fixture_key'],columns='configuration_id',values=['log_loss_case','rps_case'])
        keys=wide.index
        if cohort=='experiment_b_common':
            valid=wide.dropna(subset=[(m,c) for m in ['log_loss_case','rps_case'] for c in ['uniform_expanding']+NONUNIFORM]).index
        elif cohort=='all20_common':
            valid=wide.dropna(subset=[(m,c) for m in ['log_loss_case','rps_case'] for c in ALL20]).index
        else: valid=keys
        for cid in configs:
            z=g[g.configuration_id.eq(cid)]
            if cohort!='configuration_successful': z=z.set_index(['competition_code','competition','cycle','fixture_key']).loc[valid].reset_index()
            if z.empty: continue
            comp=z.groupby(['competition_code','competition']).agg(fixtures=('fixture_key','size'),log_loss=('log_loss_case','mean'),rps=('rps_case','mean')).reset_index()
            rows.append(dict(gender=gender,configuration_id=cid,cohort=cohort,aggregation='match_weighted',
                fixtures=len(z),competitions=z.competition_code.nunique(),log_loss=z.log_loss_case.mean(),rps=z.rps_case.mean()))
            rows.append(dict(gender=gender,configuration_id=cid,cohort=cohort,aggregation='equal_competition',
                fixtures=len(z),competitions=len(comp),log_loss=comp.log_loss.mean(),rps=comp.rps.mean()))
    return pd.DataFrame(rows)


def pairwise_vs_expanding(scored:pd.DataFrame)->pd.DataFrame:
    out=[]
    for gender,g in scored.groupby('gender',sort=True):
        for cid in NONUNIFORM:
            a=g[g.configuration_id.eq('uniform_expanding')].set_index(['competition_code','competition','cycle','fixture_key'])
            b=g[g.configuration_id.eq(cid)].set_index(['competition_code','competition','cycle','fixture_key'])
            aa=a[['log_loss_case','rps_case']].rename(columns={'log_loss_case':'log_loss_case_reference','rps_case':'rps_case_reference'})
            bb=b[['log_loss_case','rps_case']].rename(columns={'log_loss_case':'log_loss_case_candidate','rps_case':'rps_case_candidate'})
            j=aa.join(bb,how='inner').dropna()
            if j.empty:
                out.append(dict(gender=gender,reference_configuration='uniform_expanding',candidate_configuration=cid,common_fixtures=0,eligible_competitions=0,
                    log_loss_reference_minus_candidate_match_weighted=np.nan,log_loss_reference_minus_candidate_equal_competition=np.nan,
                    rps_reference_minus_candidate_match_weighted=np.nan,rps_reference_minus_candidate_equal_competition=np.nan)); continue
            j['ll_diff']=j.log_loss_case_reference-j.log_loss_case_candidate; j['rps_diff']=j.rps_case_reference-j.rps_case_candidate
            comp=j.groupby(level=['competition_code','competition']).agg(fixtures=('ll_diff','size'),ll=('ll_diff','mean'),rps=('rps_diff','mean')).reset_index()
            out.append(dict(gender=gender,reference_configuration='uniform_expanding',candidate_configuration=cid,
                common_fixtures=len(j),eligible_competitions=len(comp),
                log_loss_reference_minus_candidate_match_weighted=j.ll_diff.mean(),
                log_loss_reference_minus_candidate_equal_competition=comp.ll.mean(),
                rps_reference_minus_candidate_match_weighted=j.rps_diff.mean(),
                rps_reference_minus_candidate_equal_competition=comp.rps.mean()))
    return pd.DataFrame(out)


def selected_vs_expanding(scored:pd.DataFrame,selection:pd.DataFrame)->pd.DataFrame:
    rows=[]
    for strategy in FAMILIES:
        sm=selection[selection.selection_strategy.eq(strategy)&selection.selection_status.eq('selected')]
        for gender in ['men','women']:
            sums=[]
            for r in sm[sm.gender.eq(gender)].itertuples(index=False):
                g=scored[(scored.gender==gender)&(scored.competition_code==r.competition_code)]
                a=g[g.configuration_id.eq('uniform_expanding')].set_index(['cycle','fixture_key'])
                b=g[g.configuration_id.eq(r.selected_configuration)].set_index(['cycle','fixture_key'])
                aa=a[['log_loss_case','rps_case']].rename(columns={'log_loss_case':'log_loss_case_reference','rps_case':'rps_case_reference'})
                bb=b[['log_loss_case','rps_case']].rename(columns={'log_loss_case':'log_loss_case_candidate','rps_case':'rps_case_candidate'})
                j=aa.join(bb,how='inner').dropna()
                if j.empty: continue
                sums.append(dict(competition_code=r.competition_code,competition=r.competition,selected_configuration=r.selected_configuration,
                    common_fixtures=len(j),log_loss_reference_minus_candidate=float((j.log_loss_case_reference-j.log_loss_case_candidate).mean()),
                    rps_reference_minus_candidate=float((j.rps_case_reference-j.rps_case_candidate).mean()),
                    selected_log_loss=float(j.log_loss_case_candidate.mean()),expanding_log_loss=float(j.log_loss_case_reference.mean()),
                    selected_rps=float(j.rps_case_candidate.mean()),expanding_rps=float(j.rps_case_reference.mean())))
            for r in sums: rows.append(dict(gender=gender,selection_strategy=strategy,record_type='competition',**r))
            if sums:
                d=pd.DataFrame(sums)
                rows.append(dict(gender=gender,selection_strategy=strategy,record_type='equal_competition',
                    competition_code='',competition='',selected_configuration='',common_fixtures=int(d.common_fixtures.sum()),
                    log_loss_reference_minus_candidate=float(d.log_loss_reference_minus_candidate.mean()),
                    rps_reference_minus_candidate=float(d.rps_reference_minus_candidate.mean()),selected_log_loss=np.nan,
                    expanding_log_loss=np.nan,selected_rps=np.nan,expanding_rps=np.nan))
                rows.append(dict(gender=gender,selection_strategy=strategy,record_type='match_weighted',
                    competition_code='',competition='',selected_configuration='',common_fixtures=int(d.common_fixtures.sum()),
                    log_loss_reference_minus_candidate=float(np.average(d.log_loss_reference_minus_candidate,weights=d.common_fixtures)),
                    rps_reference_minus_candidate=float(np.average(d.rps_reference_minus_candidate,weights=d.common_fixtures)),selected_log_loss=np.nan,
                    expanding_log_loss=np.nan,selected_rps=np.nan,expanding_rps=np.nan))
    return pd.DataFrame(rows)


def preflight()->dict:
    scientific=base.verify_scientific_manifest(); integrity=verify_task31_artifacts()
    t31_perf=pd.read_csv(TASK31/'oos_performance_summary.csv')
    t31_common=t31_perf[(t31_perf.gender=='women')&(t31_perf.cohort=='seven_window_common')]
    eq=t31_common[t31_common.aggregation.eq('equal_competition')].sort_values('log_loss')
    mw=t31_common[t31_common.aggregation.eq('match_weighted')].sort_values('log_loss')
    if eq.iloc[0].configuration_id!='uniform_24_months' or not np.isclose(eq.iloc[0].log_loss,.930549,atol=5e-7,rtol=0):
        raise RuntimeError('Task 31 women equal-competition minimum correction does not match frozen result')
    if mw.iloc[0].configuration_id!='uniform_12_months':
        raise RuntimeError('Task 31 women match-weighted minimum correction does not match frozen result')
    t31_doc=(ROOT/'docs/study5_historical_window_evaluation_v1.0.0.md').read_text()
    if 'reference/baseline loss minus candidate loss; positive values favor the named candidate' not in t31_doc:
        raise RuntimeError('Task 31 baseline/candidate sign convention is not documented')
    correction_check={'status':'PASS','women_equal_competition_minimum_configuration':str(eq.iloc[0].configuration_id),
        'women_equal_competition_minimum_log_loss':float(eq.iloc[0].log_loss),
        'women_match_weighted_minimum_configuration':str(mw.iloc[0].configuration_id),
        'contrast_sign_convention_documented':True,'reporting_only_no_refit':True}
    cfg=pd.read_csv(base.V1/'experimental_configuration_matrix.csv',keep_default_na=False)
    if set(cfg.configuration_id)!=set(ALL20): raise RuntimeError('Frozen 20-configuration matrix mismatch')
    roles=pd.read_csv(base.V1/'competition_cycle_role_matrix.csv',keep_default_na=False)
    if roles.proposed_role.eq('initial_validation').sum()!=38 or roles.proposed_role.eq('out_of_sample').sum()!=144:
        raise RuntimeError('Frozen 38 competition/144 fold eligibility mismatch')
    fixtures=load_fixtures(); fixtures['date']=pd.to_datetime(fixtures.date,errors='raise').dt.normalize()
    fixtures['cycle']=fixtures.cycle.map(base.canonical_cycle); roles['cycle']=roles.cycle.map(base.canonical_cycle)
    target=fixtures.merge(roles[['gender','competition_code','cycle','cycle_status','proposed_role','candidate_result_fixtures']],
        left_on=['gender','code','cycle'],right_on=['gender','competition_code','cycle'],how='inner',validate='many_to_one')
    target=target[target.proposed_role.isin(['initial_validation','out_of_sample'])].copy()
    actual=target.groupby(['gender','competition_code','cycle']).size().to_dict()
    if any(int(actual.get((r.gender,r.competition_code,r.cycle),0))!=int(r.candidate_result_fixtures) for r in roles[roles.proposed_role.isin(['initial_validation','out_of_sample'])].itertuples(index=False)):
        raise RuntimeError('Frozen candidate fixture counts do not match result archive')
    fp=pd.read_csv(base.V02/'training_history_fingerprints.csv',keep_default_na=False)
    fp_map={(r.gender,r.competition_code,r.prediction_date,r.configuration_id):r._asdict() for r in fp.itertuples(index=False)}
    target_dates=target.groupby(['gender','code','date']).size().reset_index(name='n')
    missing=[]
    for r in target_dates.itertuples(index=False):
        day=pd.Timestamp(r.date).date().isoformat()
        for cid in ALL20:
            if (r.gender,r.code,day,cid) not in fp_map: missing.append((r.gender,r.code,day,cid))
    if missing: raise RuntimeError(f'Missing frozen fingerprint inventory rows: {missing[:5]}')
    cycle_audit=make_cycle_audit(fixtures,roles)
    # Probe every prediction cycle/configuration against the frozen weighted-history
    # fingerprints before any model fit; this validates season gaps and zero support.
    probe_rows=0; mismatches=[]
    for (gender,code,cycle),tg in target.groupby(['gender','code','cycle'],sort=True):
        day=pd.Timestamp(tg.date.min()).normalize()
        history=fixtures[(fixtures.gender==gender)&(fixtures.code==code)&(fixtures.date<day)]
        history=history.sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
        for cid in NONUNIFORM:
            w=weight_vector(history,cid,day,str(cycle)); keep=np.isfinite(w)&(w>0)
            ip,fp_calc=base.fingerprint(history.loc[keep].reset_index(drop=True),np.asarray(w[keep],dtype=np.float64))
            frozen=fp_map[(gender,code,day.date().isoformat(),cid)]; probe_rows+=1
            if fp_calc!=frozen['weighted_fit_fingerprint'] or ip!=frozen['positive_input_fingerprint']:
                mismatches.append({'gender':gender,'competition_code':code,'cycle':cycle,'date':day.date().isoformat(),
                    'configuration_id':cid,'computed':fp_calc,'frozen':frozen['weighted_fit_fingerprint']})
    if mismatches: raise RuntimeError('Frozen configuration fingerprint probe failed: '+json.dumps(mismatches[:10]))
    model_fp=base.model_spec_fingerprint()
    return {'scientific_manifest_verification':scientific,'task31_artifact_integrity':integrity,
        'task31_reporting_correction_check':correction_check,
        'protocol_version':'1.0.0','candidate_competitions':38,'candidate_oos_folds':144,
        'validation_fixtures':int(target.proposed_role.eq('initial_validation').sum()),
        'oos_fixtures':int(target.proposed_role.eq('out_of_sample').sum()),
        'nonuniform_configuration_count':len(NONUNIFORM),'all20_fingerprint_rows_checked':len(target_dates)*len(ALL20),
        'nonuniform_cycle_fingerprint_probes':probe_rows,
        'task31_predictions_reused':True,'team_eligibility_zero_weight_rule':'filter w <= 0 before teams, ESS and fit',
        'model_spec_fingerprint':model_fp,'season_cycle_audit_rows':len(cycle_audit),
        'season_cycle_skipped_pairs':int(cycle_audit.skipped_cycle_case.sum()),'status':'PASS',
        '_fixtures':fixtures,'_roles':roles,'_fp_map':fp_map,'_target':target,'_cycle_audit':cycle_audit}


def write_svg_chart(path:Path,labels:list[str],series:dict[str,list[float]],title:str,y_label:str,
        y_min:float|None=None,y_max:float|None=None)->None:
    width,height=1300,620; left,right,top,bottom=92,34,72,178
    all_values=[float(v) for vals in series.values() for v in vals if np.isfinite(v)]
    if not all_values: raise RuntimeError(f'No finite values for figure {path.name}')
    lo=float(y_min if y_min is not None else min(all_values)-.02)
    hi=float(y_max if y_max is not None else max(all_values)+.02)
    if hi<=lo: hi=lo+1
    plot_w=width-left-right; plot_h=height-top-bottom; n=max(1,len(labels)); group=plot_w/n
    colors=['#4c78a8','#f58518']; count=max(1,len(series)); bar_w=min(22,group*.32/count)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width/2}" y="34" text-anchor="middle" font-family="Arial" font-size="20" font-weight="bold">{escape(title)}</text>']
    for i in range(6):
        val=lo+(hi-lo)*i/5; y=top+plot_h-(val-lo)/(hi-lo)*plot_h
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#dddddd"/>')
        parts.append(f'<text x="{left-12}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="12">{val:.2f}</text>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#333"/>')
    parts.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{width-right}" y2="{top+plot_h}" stroke="#333"/>')
    parts.append(f'<text transform="translate(24 {top+plot_h/2}) rotate(-90)" text-anchor="middle" font-family="Arial" font-size="14">{escape(y_label)}</text>')
    for j,label in enumerate(labels):
        center=left+(j+.5)*group
        for k,(name,values) in enumerate(series.items()):
            value=float(values[j]) if j<len(values) else np.nan
            if not np.isfinite(value): continue
            x=center+(k-(count-1)/2)*bar_w; y=top+plot_h-(value-lo)/(hi-lo)*plot_h
            h=max(0,top+plot_h-y)
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w*.92:.1f}" height="{h:.1f}" fill="{colors[k%len(colors)]}"/>')
        parts.append(f'<text transform="translate({center:.1f} {top+plot_h+20}) rotate(-48)" text-anchor="end" font-family="Arial" font-size="11">{escape(label)}</text>')
    legend_x=left
    for k,name in enumerate(series):
        x=legend_x+k*140
        parts.append(f'<rect x="{x}" y="{height-26}" width="14" height="14" fill="{colors[k%len(colors)]}"/>')
        parts.append(f'<text x="{x+20}" y="{height-14}" font-family="Arial" font-size="12">{escape(name.title())}</text>')
    parts.append('</svg>')
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text('\n'.join(parts)+'\n',encoding='utf-8')


def summarize(validation:pd.DataFrame,oos:pd.DataFrame,selection:pd.DataFrame,pre:dict,started:str,wall:float,stage_summaries:list[dict])->dict:
    scored=base.fixture_metric_arrays(oos)
    performance=pd.concat([agg_score(scored,ALL20,'configuration_successful'),
        agg_score(scored,['uniform_expanding']+NONUNIFORM,'experiment_b_common'),
        agg_score(scored,ALL20,'all20_common')],ignore_index=True)
    performance.to_csv(OUT/'oos_performance_summary.csv',index=False)
    pairs=pairwise_vs_expanding(scored); pairs.to_csv(OUT/'oos_pairwise_vs_uniform_expanding.csv',index=False)
    selected=selected_vs_expanding(scored,selection); selected.to_csv(OUT/'oos_validation_selected_vs_expanding.csv',index=False)
    coverage=[]
    for (gender,cid),g in oos.groupby(['gender','configuration_id'],sort=True):
        coverage.append(dict(gender=gender,configuration_id=cid,candidate_forecast_rows=len(g),successful=int(g.status.eq('ok').sum()),
            coverage_pct=100*float(g.status.eq('ok').mean()),fit_failed=int(g.status.eq('fit_failed').sum()),
            empty_positive_support=int(g.status.eq('empty_positive_support').sum()),prediction_failed=int(g.status.eq('prediction_failed').sum()),
            convergence_success=int((g.optimizer_success.astype(str).str.lower()=='true').sum())))
    coverage=pd.DataFrame(coverage); coverage.to_csv(OUT/'oos_coverage_by_gender_configuration.csv',index=False)
    failures=(oos[oos.status.ne('ok')].groupby(['gender','configuration_id','status','error'],dropna=False).size()
        .rename('failed_forecast_rows').reset_index()); failures.to_csv(OUT/'oos_failure_reasons.csv',index=False)
    # Competition-season diagnostics retain all configurations and the positive-weight support only.
    diag=[]; team=[]
    for (gender,code,comp,cycle,cid),g in oos.groupby(['gender','competition_code','competition','cycle','configuration_id'],sort=True):
        diag.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,configuration_id=cid,
            candidate_fixtures=len(g),training_matches_min=g.training_matches.min(),training_matches_median=g.training_matches.median(),
            training_matches_q10=g.training_matches.quantile(.1),training_matches_q90=g.training_matches.quantile(.9),
            training_matches_max=g.training_matches.max(),positive_weight_matches_min=g.training_matches.min(),
            competition_ess_median=g.competition_weighted_ess.median(),competition_ess_q10=g.competition_weighted_ess.quantile(.1),
            competition_ess_q90=g.competition_weighted_ess.quantile(.9),home_team_ess_median=g.home_team_ess.median(),
            away_team_ess_median=g.away_team_ess.median(),team_observations_min=min(g.home_training_observations.min(),g.away_training_observations.min()),
            team_observations_median=pd.concat([g.home_training_observations,g.away_training_observations]).median(),
            team_observations_max=max(g.home_training_observations.max(),g.away_training_observations.max()),
            realized_history_span_median_days=g.realized_positive_history_span_days.median(),
            full_window_available_pct=100*g.full_window_available.astype(str).str.lower().eq('true').mean(),
            cold_start_team_slots=int(g.prediction_team_cold_starts.sum()),zero_weight_rows_median=g.zero_weight_rows_excluded.median()))
        for hcol,ecol in [('home_team','home_training_observations'),('away_team','away_training_observations')]:
            t=g[[hcol,ecol]].rename(columns={hcol:'team',ecol:'observations'})
            for name,z in t.groupby('team',sort=True):
                team.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,configuration_id=cid,team=name,
                    fixture_team_slots=len(z),observations_min=z.observations.min(),observations_q10=z.observations.quantile(.1),
                    observations_median=z.observations.median(),observations_q90=z.observations.quantile(.9),
                    observations_max=z.observations.max(),zero_observation_fixture_slots=int(z.observations.eq(0).sum())))
    pd.DataFrame(diag).to_csv(OUT/'oos_competition_season_training_diagnostics.csv',index=False)
    pd.DataFrame(team).to_csv(OUT/'oos_team_training_observation_summary.csv',index=False)
    # Season level metrics, retaining successful, B-common and all-20-common cohorts.
    season=[]
    for (gender,code,comp,cycle),g in scored.groupby(['gender','competition_code','competition','cycle'],sort=True):
        wide=g.pivot(index='fixture_key',columns='configuration_id',values=['log_loss_case','rps_case'])
        bkeys=wide.dropna(subset=[(m,c) for m in ['log_loss_case','rps_case'] for c in ['uniform_expanding']+NONUNIFORM]).index
        allkeys=wide.dropna(subset=[(m,c) for m in ['log_loss_case','rps_case'] for c in ALL20]).index
        for cid,z in g.groupby('configuration_id',sort=True):
            for cohort,keys in [('configuration_successful',None),('experiment_b_common',bkeys),('all20_common',allkeys)]:
                q=z if keys is None else z[z.fixture_key.isin(keys)]
                season.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,
                    configuration_id=cid,cohort=cohort,fixtures=len(q),log_loss=q.log_loss_case.mean() if len(q) else np.nan,
                    rps=q.rps_case.mean() if len(q) else np.nan))
    pd.DataFrame(season).to_csv(OUT/'oos_season_level_performance.csv',index=False)
    selected_distribution=(selection[selection.selection_status.eq('selected')]
        .groupby(['gender','selection_strategy','selected_configuration']).size().rename('competitions').reset_index())
    selected_distribution.to_csv(OUT/'selected_configuration_distribution.csv',index=False)
    # Descriptive means on gender-stratified common samples.
    labels=ALL20
    FIG.mkdir(parents=True,exist_ok=True)
    log_series={}
    for gender in ['men','women']:
        sub=performance[(performance.gender==gender)&(performance.cohort=='experiment_b_common')&
                        (performance.aggregation=='equal_competition')].set_index('configuration_id').reindex(labels)
        log_series[gender]=sub.log_loss.to_list()
    write_svg_chart(FIG/'experiment_b_common_equal_competition_log_loss.svg',labels,log_series,
        'Temporal weighting: Experiment B common-sample equal-competition Log Loss','Log Loss (lower is better)')
    cov=coverage.pivot(index='configuration_id',columns='gender',values='coverage_pct').reindex(labels)
    cov_series={g:cov[g].to_list() for g in ['men','women'] if g in cov}
    write_svg_chart(FIG/'prediction_coverage_all_configurations.svg',labels,cov_series,
        'Full-denominator OOS prediction coverage','Successful forecasts (%)',0,100)
    expected={'candidate_competitions':38,'candidate_oos_folds':144,'validation_fixture_denominator':10394,
        'oos_fixture_denominator':40424,'nonuniform_validation_rows':10394*13,'nonuniform_oos_rows':40424*13,
        'all20_validation_rows':10394*20,'all20_oos_rows':40424*20}
    if len(validation)!=expected['all20_validation_rows'] or len(oos)!=expected['all20_oos_rows']:
        raise RuntimeError(f'Full forecast row count mismatch {len(validation)} / {len(oos)}')
    report={'protocol_version':'1.0.0','experiment':'B temporal weighting','status':'completed',
        'started_utc':started,'finished_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
        'exact_end_to_end_wall_seconds':wall,'wall_time_scope':'final successful resume invocation from preflight through report and integrity manifest; all fitting checkpoints were already complete and verified on this invocation',
        'full_wall_time_across_initial_invocation_and_resume_exactly_captured':False,
        'completed_checkpoint_fit_cpu_seconds':sum(x['fit_runtime_seconds'] for x in stage_summaries),
        'workers':2,'scratch_dir':'/private/tmp/study5_task32_temporal_weighting',
        'scientific_manifest_verification':pre['scientific_manifest_verification'],'task31_artifact_integrity':pre['task31_artifact_integrity'],
        'expected_counts':expected,'generated_counts':{'validation_rows':len(validation),'oos_rows':len(oos),
            'validation_successful_rows':int(validation.status.eq('ok').sum()),'oos_successful_rows':int(oos.status.eq('ok').sum()),
            'oos_failed_rows':int(oos.status.ne('ok').sum()),'selection_rows':len(selection),
            'selected_rows':int(selection.selection_status.eq('selected').sum()),'unavailable_rows':int(selection.selection_status.ne('selected').sum())},
        'selection_persisted_before_oos_execution':True,'failed_fits_retried':False,'stage_execution':stage_summaries,
        'fingerprint_reuse':{'preflight_rows_checked':pre['all20_fingerprint_rows_checked'],
            'fit_cache_reuse_hits':sum(x['fit_cache_reuse_hits'] for x in stage_summaries),
            'prediction_cache_reuse_hits':sum(x['prediction_cache_reuse_hits'] for x in stage_summaries)},
        'cycle_geometric_distance_audit':{'rows':pre['season_cycle_audit_rows'],'skipped_cycle_pairs':pre['season_cycle_skipped_pairs'],
            'distance':'difference in parsed season start years; skipped years are not compressed'},
        'task31_reporting_only_corrections':{'preserved_original_prediction_artifacts':True,
            'women_seven_window_common_equal_competition_log_loss_minimum':'uniform_24_months = 0.930549',
            'women_seven_window_common_match_weighted_log_loss_minimum':'uniform_12_months',
            'contrast_sign_convention':'reference/baseline loss minus candidate loss; positive favors candidate',
            'status':'verified in Task 31 report and carried forward; no Experiment A refit'},
        'contrast_sign_convention':'reference/baseline loss minus candidate loss; positive favors candidate',
        'summary':{'validation_rows':len(validation),'oos_rows':len(oos),'selected':int(selection.selection_status.eq('selected').sum()),
            'unavailable':int(selection.selection_status.ne('selected').sum())}}
    atomic_json(OUT/'execution_report.json',report)
    write_report_and_notebook(report,performance,coverage,pairs,selected,selection,selected_distribution)
    return report


def md_table(headers:list[str],rows:list[list[object]])->str:
    def cell(x): return '' if pd.isna(x) else str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+
        ['| '+' | '.join(cell(v) for v in row)+' |' for row in rows])


def write_report_and_notebook(report:dict,performance:pd.DataFrame,coverage:pd.DataFrame,pairs:pd.DataFrame,
        selected_vs:pd.DataFrame,selection:pd.DataFrame,distribution:pd.DataFrame)->None:
    common=performance[(performance.cohort=='experiment_b_common')&(performance.aggregation=='equal_competition')]
    score_rows=[]
    for gender in ['men','women']:
        for cid in ['uniform_expanding']+NONUNIFORM:
            r=common[(common.gender==gender)&(common.configuration_id==cid)]
            m=performance[(performance.gender==gender)&(performance.configuration_id==cid)&
                (performance.cohort=='experiment_b_common')&(performance.aggregation=='match_weighted')]
            if len(r): score_rows.append([gender,cid,int(r.fixtures.iloc[0]),int(r.competitions.iloc[0]),
                f'{r.log_loss.iloc[0]:.6f}',f'{r.rps.iloc[0]:.6f}',
                f'{m.log_loss.iloc[0]:.6f}' if len(m) else '',f'{m.rps.iloc[0]:.6f}' if len(m) else ''])
    cov_rows=[[r.gender,r.configuration_id,int(r.candidate_forecast_rows),int(r.successful),f'{r.coverage_pct:.2f}%',
        int(r.fit_failed),int(r.empty_positive_support),int(r.prediction_failed)] for r in coverage.itertuples(index=False)]
    pair_rows=[[r.gender,r.candidate_configuration,int(r.common_fixtures),int(r.eligible_competitions),
        f'{r.log_loss_reference_minus_candidate_equal_competition:.6f}',f'{r.log_loss_reference_minus_candidate_match_weighted:.6f}',
        f'{r.rps_reference_minus_candidate_equal_competition:.6f}',f'{r.rps_reference_minus_candidate_match_weighted:.6f}']
        for r in pairs.itertuples(index=False)]
    sel_rows=[]
    for strategy in FAMILIES:
        for gender in ['men','women']:
            g=selected_vs[(selected_vs.selection_strategy==strategy)&(selected_vs.gender==gender)&
                (selected_vs.record_type.isin(['equal_competition','match_weighted']))]
            for r in g.itertuples(index=False): sel_rows.append([gender,strategy,r.record_type,int(r.common_fixtures),
                f'{r.log_loss_reference_minus_candidate:.6f}',f'{r.rps_reference_minus_candidate:.6f}'])
    doc=ROOT/'docs/study5_temporal_weighting_evaluation_v1.0.0.md'
    text=f'''# Study 5 — Temporal Weighting Evaluation (Experiment B)

## Execution and integrity

The frozen scientific manifest passed ({report['scientific_manifest_verification']['verified_entries']} of {report['scientific_manifest_verification']['manifest_entries']} entries); the separate runtime benchmark amendment matched its recorded hash. All {report['task31_artifact_integrity']['verified']} Task 31 artifacts passed their integrity manifest. Task 31 values were checked without refitting: women’s seven-window common-sample equal-competition Log Loss minimum is 24 months (0.930549); the match-weighted minimum is 12 months. Both Task 31 report tables use **reference/baseline loss minus candidate loss; positive favors the candidate**. These are reporting-only corrections; Task 31 prediction artifacts remain unchanged.

Experiment B evaluated the 13 frozen nonuniform configurations. The seven uniform configurations were reused from Task 31. Combined artifacts contain {report['expected_counts']['all20_validation_rows']:,} validation rows and {report['expected_counts']['all20_oos_rows']:,} OOS rows across all 20 configurations. Validation completed first; four selection-specific validation intersections and manifests were persisted before OOS processing. No fit was retried and no configuration was selected from OOS results. The exact wall time for the successful resume invocation (preflight, verification/reuse of completed validation and OOS checkpoints, aggregation and artifact generation) was {report['exact_end_to_end_wall_seconds']:.2f} seconds ({report['exact_end_to_end_wall_seconds']/60:.2f} minutes) with two workers. The combined Task 32 fit-call CPU time recorded in the checkpoints was {report['completed_checkpoint_fit_cpu_seconds']/60:.2f} minutes. The earlier invocation completed all fits but hit consolidation errors, so its complete elapsed wall time is not recoverable; no fitting was repeated. Scratch checkpoints were stored in `/private/tmp/study5_task32_temporal_weighting`.

## Experiment B common-sample performance

The common sample is the successful intersection across uniform expanding and all 13 nonuniform configurations, separately within men’s and women’s OOS fixtures. Lower Log Loss/RPS is better. Equal-competition and match-weighted aggregation are both shown.

'''+md_table(['Gender','Configuration','Fixtures','Competitions','LL equal-comp','RPS equal-comp','LL match-weighted','RPS match-weighted'],score_rows)+'''

## Full-denominator coverage

Coverage uses all candidate OOS fixtures in the denominator; failures remain in the prediction and failure artifacts.

'''+md_table(['Gender','Configuration','Candidates','Successes','Coverage','Fit failures','Empty support','Prediction failures'],cov_rows)+'''

## Individual comparisons with uniform expanding

All contrasts use **reference/baseline loss minus candidate loss; positive values favor the candidate**. Uniform expanding is the reference and the named weighted configuration is the candidate. Each comparison uses its own paired successful fixture intersection.

'''+md_table(['Gender','Candidate','Paired fixtures','Competitions','LL Δ equal-comp','LL Δ match-weighted','RPS Δ equal-comp','RPS Δ match-weighted'],pair_rows)+'''

## Validation-selected strategies

Selection uses each strategy’s own successful validation fixture intersection, at least 40 common successful fixtures, and at least 80% of that competition’s validation fixtures. The 100-fixture sensitivity is stored. Family ties follow the frozen parameter preferences; overall ties prefer uniform expanding, then higher mean competition ESS on identical fixtures, then lexical configuration ID. Unavailable selections have no fallback.

'''+md_table(['Gender','Strategy','Aggregation','Paired OOS fixtures','LL expanding − selected','RPS expanding − selected'],sel_rows)+'''

Selected parameters are summarized in `selected_configuration_distribution.csv`; per-competition eligibility and unavailable selections are in `fixed_selection_manifest.csv`. These are descriptive estimates only; no bootstrap inference was run.

## Training history and season distances

Per-competition-season positive training counts, team-level observation quantiles, competition/team ESS, realised history span, full-window availability, and cold-starts are in `oos_competition_season_training_diagnostics.csv` and `oos_team_training_observation_summary.csv`. `season_geometric_cycle_distance_audit.csv` records the season start-year distance and keeps skipped cycle gaps (a two-year label gap has age 2, not age 1). The models use the frozen weight formulas, `w <= 0` filtering, Dixon–Coles settings, and strict `match_date < prediction_date` rule.

## Artifacts and limits

Validation and OOS forecast rows, including failures, are in `validation_predictions.parquet` and `oos_predictions.parquet`. Figures show Experiment B common-sample Log Loss and full-denominator coverage. Rolling reselection, formal statistical inference, additional fitting sensitivities, and OOS-based selection were not run.

Run from the repository root:

```bash
.venv/bin/python -m scripts.study5_temporal_weighting_evaluation_v1_0_0 --scratch-dir /private/tmp/study5_task32_temporal_weighting --workers 2
```
'''
    doc.write_text(text,encoding='utf-8')
    nb=nbformat.v4.new_notebook()
    nb.metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.12.12'}}
    nb.cells=[
        nbformat.v4.new_markdown_cell('''# Study 5 — Temporal Weighting Evaluation

Review frozen Experiment B outputs. This notebook does not fit models or perform formal inference. Contrasts are reference/baseline loss minus candidate loss; positive favors the candidate.'''),
        nbformat.v4.new_code_cell("""from pathlib import Path
import pandas as pd
from IPython.display import display, SVG
ROOT=Path.cwd()
OUT=ROOT/'results/tables/study5_temporal_weighting_evaluation/v1.0.0'
FIG=ROOT/'results/figures/study5_temporal_weighting_evaluation_v1.0.0'
performance=pd.read_csv(OUT/'oos_performance_summary.csv')
coverage=pd.read_csv(OUT/'oos_coverage_by_gender_configuration.csv')
selection=pd.read_csv(OUT/'fixed_selection_manifest.csv')
display(performance.query(\"cohort == 'experiment_b_common'\"))
display(coverage)
display(selection.groupby(['gender','selection_strategy','selection_status']).size().rename('competitions').reset_index())"""),
        nbformat.v4.new_markdown_cell('## Individual comparisons versus uniform expanding'),
        nbformat.v4.new_code_cell("""display(pd.read_csv(OUT/'oos_pairwise_vs_uniform_expanding.csv'))
display(pd.read_csv(OUT/'oos_validation_selected_vs_expanding.csv'))"""),
        nbformat.v4.new_markdown_cell('## Training diagnostics and season distances'),
        nbformat.v4.new_code_cell("""display(pd.read_csv(OUT/'oos_competition_season_training_diagnostics.csv'))
display(pd.read_csv(OUT/'season_geometric_cycle_distance_audit.csv').query('skipped_cycle_case'))"""),
        nbformat.v4.new_code_cell("""display(SVG(filename=str(FIG/'experiment_b_common_equal_competition_log_loss.svg')))
display(SVG(filename=str(FIG/'prediction_coverage_all_configurations.svg')))""")]
    nbformat.write(nb,ROOT/'notebooks/25_study5_temporal_weighting_evaluation.ipynb')


def finalize_artifact_manifest(report_path:Path)->None:
    report=json.loads(report_path.read_text()); entries=[]
    files=[p for p in OUT.iterdir() if p.is_file() and p.name!='artifact_integrity_manifest.json']
    files += [p for p in FIG.iterdir() if p.is_file()]
    files += [ROOT/'scripts/study5_temporal_weighting_evaluation_v1_0_0.py',ROOT/'notebooks/25_study5_temporal_weighting_evaluation.ipynb',ROOT/'docs/study5_temporal_weighting_evaluation_v1.0.0.md']
    for p in sorted(set(files)): entries.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
    integrity={'protocol_version':'1.0.0','manifest_generated_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
        'hash_algorithm':'SHA-256','artifact_count':len(entries),'artifacts':entries,
        'source_manifests':[{'path':'results/tables/study5_research_protocol/v1.0.0/reproducibility_manifest.json','sha256':sha(base.MANIFEST_PATH)},
            {'path':'results/tables/study5_historical_window_evaluation/v1.0.0/artifact_integrity_manifest.json','sha256':sha(TASK31/'artifact_integrity_manifest.json')}],
        'execution_report_sha256':sha(report_path),'exact_wall_seconds':report['exact_end_to_end_wall_seconds']}
    atomic_json(OUT/'artifact_integrity_manifest.json',integrity)


def main()->int:
    parser=argparse.ArgumentParser(); parser.add_argument('--scratch-dir',type=Path,default=Path('/private/tmp/study5_task32_temporal_weighting'))
    parser.add_argument('--workers',type=int,default=2); parser.add_argument('--preflight-only',action='store_true'); args=parser.parse_args()
    if args.workers!=2: raise ValueError('Frozen execution plan requires two workers')
    started=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'); t0=time.perf_counter()
    p=preflight(); OUT.mkdir(parents=True,exist_ok=True); FIG.mkdir(parents=True,exist_ok=True); args.scratch_dir.mkdir(parents=True,exist_ok=True)
    p['_cycle_audit'].to_csv(OUT/'season_geometric_cycle_distance_audit.csv',index=False)
    pre_public={k:v for k,v in p.items() if not k.startswith('_')}
    atomic_json(OUT/'execution_preflight_manifest.json',pre_public)
    if args.preflight_only:
        print(json.dumps(pre_public,indent=2)); return 0
    fixtures=p['_fixtures']; roles=p['_roles']; fp_map=p['_fp_map']; model_fp=p['model_spec_fingerprint']
    script_hash=CHECKPOINT_EXECUTION_SIGNATURE_SHA256
    # Initial validation is always the first fitted stage.
    vjobs=build_tasks('validation',roles,fixtures,fp_map,model_fp,args.scratch_dir)
    vnew,vsummary=run_stage('validation',vjobs,p['scientific_manifest_verification']['manifest_sha256'],script_hash)
    task31v=pd.read_parquet(TASK31/'validation_predictions.parquet')
    task31v=task31v[task31v.configuration_id.isin(UNIFORM)].copy(); task31v['forecast_source']='task31_reused'
    vnew['forecast_source']='task32_fitted'
    validation=pd.concat([task31v,vnew],ignore_index=True)
    if validation.duplicated(['gender','competition_code','fixture_key','configuration_id']).any(): raise RuntimeError('Duplicate validation fixture/configuration rows')
    if len(validation)!=10394*20: raise RuntimeError('Validation full 20-configuration denominator mismatch')
    atomic_parquet(validation,OUT/'validation_predictions.parquet')
    selection=make_selection(validation)
    atomic_parquet(selection,OUT/'fixed_selection_manifest.parquet')
    selection.to_csv(OUT/'fixed_selection_manifest.csv',index=False,lineterminator='\n')
    select_meta={'protocol_version':'1.0.0','persisted_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
        'validation_predictions_sha256':sha(OUT/'validation_predictions.parquet'),'selection_csv_sha256':sha(OUT/'fixed_selection_manifest.csv'),
        'selection_parquet_sha256':sha(OUT/'fixed_selection_manifest.parquet'),'rows':len(selection),
        'candidate_configurations_by_strategy':{k:v for k,v in FAMILIES.items()},
        'adequacy':{'primary_common_successes':40,'minimum_validation_cycle_fraction':.8,'sensitivity_common_successes':100},
        'tie_tolerance':1e-12,'oos_results_used':False}
    atomic_json(OUT/'fixed_selection_manifest.json',select_meta)
    print(f'Persisted four validation-selected strategies: {selection.selection_status.eq("selected").sum()} selected rows, {selection.selection_status.ne("selected").sum()} unavailable; OOS has not run yet.',flush=True)
    # Only after the selection manifests are durable do OOS fits and OOS scoring begin.
    ojobs=build_tasks('out_of_sample',roles,fixtures,fp_map,model_fp,args.scratch_dir)
    onew,osummary=run_stage('oos',ojobs,p['scientific_manifest_verification']['manifest_sha256'],script_hash)
    task31o=pd.read_parquet(TASK31/'oos_predictions.parquet'); task31o=task31o[task31o.configuration_id.isin(UNIFORM)].copy(); task31o['forecast_source']='task31_reused'
    onew['forecast_source']='task32_fitted'
    oos=pd.concat([task31o,onew],ignore_index=True)
    if oos.duplicated(['gender','competition_code','fixture_key','configuration_id']).any(): raise RuntimeError('Duplicate OOS fixture/configuration rows')
    if len(oos)!=40424*20: raise RuntimeError('OOS full 20-configuration denominator mismatch')
    atomic_parquet(oos,OUT/'oos_predictions.parquet')
    report=summarize(validation,oos,selection,p,started,time.perf_counter()-t0,[vsummary,osummary])
    # Capture elapsed wall from UTC timestamps rather than a monotonic clock that may
    # pause while the host sleeps. Re-render report/notebook with the final timestamp.
    finished=datetime.now(timezone.utc)
    started_dt=datetime.fromisoformat(started.replace('Z','+00:00'))
    report['finished_utc']=finished.isoformat(timespec='seconds').replace('+00:00','Z')
    report['exact_end_to_end_wall_seconds']=(finished-started_dt).total_seconds()
    report['wall_time_scope']='final successful resume invocation from preflight through final report and artifact manifest; all fitting checkpoints were already complete and verified on this invocation'
    atomic_json(OUT/'execution_report.json',report)
    write_report_and_notebook(report,
        pd.read_csv(OUT/'oos_performance_summary.csv'),pd.read_csv(OUT/'oos_coverage_by_gender_configuration.csv'),
        pd.read_csv(OUT/'oos_pairwise_vs_uniform_expanding.csv'),pd.read_csv(OUT/'oos_validation_selected_vs_expanding.csv'),
        selection,pd.read_csv(OUT/'selected_configuration_distribution.csv'))
    # Integrity manifest is written after the final report and notebook.
    finalize_artifact_manifest(OUT/'execution_report.json')
    print(json.dumps(report['summary'],indent=2),flush=True)
    return 0


if __name__=='__main__': raise SystemExit(main())
