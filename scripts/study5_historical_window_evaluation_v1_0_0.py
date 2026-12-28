"""Study 5 Experiment A: frozen uniform-window validation and OOS evaluation."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.metadata
import json
import math
import os
import shutil
import sys
import tempfile
import time
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

for _key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key] = '1'
os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'study5_mpl_cache'))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import penaltyblog
from penaltyblog.models import DixonColesGoalModel
from threadpoolctl import threadpool_limits

from scripts.study5_short_window_audit import load_fixtures
from src.dixon_coles_modern.evaluation import log_loss, ranked_probability_score

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT / 'results/tables/study5_research_protocol/v1.0.0'
V02 = ROOT / 'results/tables/study5_research_protocol/v0.2'
OUT = ROOT / 'results/tables/study5_historical_window_evaluation/v1.0.0'
FIGURES = ROOT / 'results/figures/study5_historical_window_evaluation_v1.0.0'
CONFIG_PATH = ROOT / 'config/study5_protocol_v1.0.0.json'
MANIFEST_PATH = V1 / 'reproducibility_manifest.json'
BENCH_MANIFEST_PATH = V1 / 'runtime_benchmark/benchmark_manifest.json'
WINDOW_IDS = ['uniform_3_months','uniform_6_months','uniform_12_months',
              'uniform_18_months','uniform_24_months','uniform_36_months','uniform_expanding']
TIE_ORDER = ['uniform_expanding','uniform_36_months','uniform_24_months',
             'uniform_18_months','uniform_12_months','uniform_6_months','uniform_3_months']
FIT_OPTIONS = {'maxiter':1000,'ftol':1e-8}
MAX_GOALS = 20
DOMAIN = b'dixon-coles-study5-fit-cache-v1.0.0\n'
# Captured before the CSV line-ending repair; keeps already completed atomic fit checkpoints resumable.
TASK_SIGNATURE_SOURCE_SHA256 = 'a98687110e15cea04078ab92c0d8589fb7780aec51d5d0dc9866719700e9f37b'


def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(payload,f,sort_keys=True,separators=(',',':'))
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)
    if hasattr(os,'O_DIRECTORY'):
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)


def verify_scientific_manifest() -> dict:
    manifest=json.loads(MANIFEST_PATH.read_text())
    entries=[]
    for key in ('inputs','frozen_v1_matrices','source_code_and_configuration','installed_model_package_sources'):
        entries.extend(manifest.get(key,[]))
    mismatches=[]; verified=[]
    benchmark_path='scripts/study5_runtime_benchmark_v1_0_0.py'
    bench=json.loads(BENCH_MANIFEST_PATH.read_text())
    bench=bench[0] if isinstance(bench,list) else bench
    amendment=bench['benchmark_source_code']
    for entry in entries:
        rel=entry.get('path') or entry.get('installed_path')
        path=Path(rel)
        if not path.is_absolute(): path=ROOT/path
        actual=sha256_file(path) if path.is_file() else 'missing'
        if rel==benchmark_path:
            if actual!=amendment['sha256']:
                mismatches.append({'path':rel,'reason':'runtime benchmark amendment hash does not match its separate execution manifest',
                                   'current':actual,'amendment_manifest':amendment['sha256']})
            elif entry['sha256']==actual:
                verified.append(rel)
            else:
                verified.append(rel+' (documented post-freeze reporting-only amendment)')
                if 'reporting-only correction' not in (ROOT/'docs/study5_runtime_benchmark_v1.0.0.md').read_text():
                    mismatches.append({'path':rel,'reason':'benchmark script amendment lacks documentation'})
        elif actual!=entry['sha256']:
            mismatches.append({'path':rel,'expected':entry['sha256'],'actual':actual})
        else: verified.append(rel)
    if mismatches: raise RuntimeError('Frozen scientific manifest check failed: '+json.dumps(mismatches))
    if penaltyblog.__version__!='1.13.1': raise RuntimeError(f'Unexpected penaltyblog version {penaltyblog.__version__}')
    return {'protocol_version':'1.0.0','manifest_sha256':sha256_file(MANIFEST_PATH),
            'manifest_entries':len(entries),'verified_entries':len(verified),'documented_benchmark_amendment':amendment,
            'amendment_report_path':'docs/study5_runtime_benchmark_v1.0.0.md','status':'PASS'}


def canonical_cycle(value: str) -> str:
    value=str(value).strip()
    if len(value)==9 and value[4] in '-/': return value[:4]+'/'+value[-2:]
    return value.replace('-', '/')


def cycle_year(value: str) -> int:
    return int(canonical_cycle(value)[:4])


def weights_for(history: pd.DataFrame, config_id: str, day: pd.Timestamp) -> np.ndarray:
    if config_id=='uniform_expanding': return np.ones(len(history),dtype=np.float64)
    months=int(config_id.removeprefix('uniform_').removesuffix('_months'))
    cutoff=day-pd.DateOffset(months=months)
    return history.date.ge(cutoff).to_numpy(dtype=np.float64)


def fingerprint(history: pd.DataFrame, weights: np.ndarray) -> tuple[str,str]:
    if '_payload' in history:
        payload=b'\n'.join(history['_payload'].to_list())
    else:
        payload=b'\n'.join(('\x1f'.join([str(r.match_key),str(r.home),str(r.away),str(int(r.hg)),str(int(r.ag)),
                                      pd.Timestamp(r.date).date().isoformat()])).encode()
                            for r in history.itertuples(index=False))
    if not len(history): return '', ''
    input_fp=sha_bytes(b'study5-positive-input-v02\n'+payload)
    wb=np.asarray(weights,dtype='<f8').tobytes(order='C')
    weighted_fp=sha_bytes(b'dixon-coles-penaltyblog-1.13.1-v02\n'+payload+b'\nweights\n'+wb)
    return input_fp,weighted_fp


def model_spec_fingerprint() -> str:
    import inspect
    from penaltyblog.models.base_model import BaseGoalsModel
    source_paths=[Path(inspect.getsourcefile(DixonColesGoalModel)),Path(inspect.getsourcefile(BaseGoalsModel)),
                  ROOT/'src/dixon_coles_modern/models.py']
    spec={'protocol':'1.0.0','package':'penaltyblog','package_version':penaltyblog.__version__,
          'fit_options':FIT_OPTIONS,'use_gradient':True,'prediction_max_goals':MAX_GOALS,
          'source_sha256':[sha256_file(p) for p in source_paths]}
    return sha_bytes(json.dumps(spec,sort_keys=True,separators=(',',':')).encode())


def result_outcome(hg:int,ag:int) -> str:
    return 'H' if hg>ag else ('A' if hg<ag else 'D')


def ess(values: np.ndarray) -> float:
    values=np.asarray(values,dtype=float)
    return float(values.sum()**2/np.square(values).sum()) if len(values) and np.square(values).sum()>0 else 0.0


def atomic_csv(df:pd.DataFrame,path:Path) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    df.to_csv(tmp,index=False,lineterminator='\n')
    with tmp.open('rb') as f: os.fsync(f.fileno())
    os.replace(tmp,path)


def execute_competition(task:dict) -> dict:
    """One competition-stage worker; bounded fit/forecast LRU keyed by registered fingerprint."""
    comp=task['competition_data'].sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
    targets=task['target_data'].sort_values(['date','match_key'],kind='stable')
    cfgs=task['config_ids']; fpd=task['fingerprint_rows']; full_start=comp.date.min()
    fit_cache=OrderedDict(); forecast_cache=OrderedDict(); cache_limit=64
    records=[]; fit_requests=0; fits=0; fit_reuse=0; forecast_reuse=0; fit_seconds=0.0; predict_seconds=0.0
    for day,fixtures_today in targets.groupby('date',sort=True):
        day=pd.Timestamp(day).normalize()
        hist=comp[comp.date.lt(day)].copy().reset_index(drop=True)
        for cid in cfgs:
            wfull=weights_for(hist,cid,day)
            keep=np.isfinite(wfull)&(wfull>0)
            supported=hist.loc[keep].copy().reset_index(drop=True); weights=np.asarray(wfull[keep],dtype=np.float64)
            ip,fp=fingerprint(supported,weights)
            meta=fpd.get((cid,day.date().isoformat()))
            if meta is None: raise RuntimeError(f'Preflight row missing: {task["code"]} {day} {cid}')
            if fp!=meta['weighted_fit_fingerprint'] or ip!=meta['positive_input_fingerprint']:
                raise RuntimeError(f'Frozen training fingerprint mismatch: {task["code"]} {day} {cid}')
            key=sha_bytes(DOMAIN+bytes.fromhex(fp)+bytes.fromhex(task['model_spec_fingerprint'])) if fp else ''
            fit_requests+=1
            if key and key in fit_cache:
                model,fit_error,fit_runtime,opt_iterations,opt_success=fit_cache.pop(key)
                fit_cache[key]=(model,fit_error,fit_runtime,opt_iterations,opt_success); fit_reuse+=1
                did_fit_reuse=True
            else:
                did_fit_reuse=False
                model=None; fit_error=''; opt_iterations=np.nan; opt_success=False; t0=time.perf_counter(); fit_runtime=0.0
                if not len(supported): fit_error='ValueError: No positive-weight training observations'
                else:
                    try:
                        with threadpool_limits(limits=1):
                            model=DixonColesGoalModel(supported.hg.astype(int).to_numpy(),supported.ag.astype(int).to_numpy(),
                                supported.home.astype(str).to_numpy(),supported.away.astype(str).to_numpy(),weights=weights)
                            expected=set(supported.home.astype(str))|set(supported.away.astype(str))
                            if set(map(str,model.teams))!=expected: raise RuntimeError('Positive-weight team universe mismatch')
                            model.fit(minimizer_options=FIT_OPTIONS.copy(),use_gradient=True)
                            opt_iterations=int(getattr(model._res,'nit',0))
                            opt_success=bool(getattr(model._res,'success',False))
                            if not model.fitted or not bool(getattr(model._res,'success',False)):
                                raise RuntimeError('Optimizer returned without success')
                    except Exception as exc:
                        model=None; fit_error=f'{type(exc).__name__}: {exc}'[:500]
                fit_runtime=time.perf_counter()-t0; fit_seconds+=fit_runtime
                if len(supported): fits+=1
                if key:
                    fit_cache[key]=(model,fit_error,fit_runtime,opt_iterations,opt_success)
                    if len(fit_cache)>cache_limit: fit_cache.popitem(last=False)
            # Training diagnostics use positive-weight rows only.
            ages=(day-supported.date).dt.days.to_numpy(dtype=np.int64) if len(supported) else np.array([],dtype=int)
            counts={}; team_ess={}
            if len(supported):
                for team in set(supported.home.astype(str))|set(supported.away.astype(str)):
                    mask=supported.home.astype(str).eq(team).to_numpy()|supported.away.astype(str).eq(team).to_numpy()
                    counts[team]=int(mask.sum()); team_ess[team]=ess(weights[mask])
            comp_ess=ess(weights)
            if cid=='uniform_expanding':
                full_available=True; nominal='expanding'; full_reason='not_applicable_unbounded_support'
            else:
                months=int(cid.removeprefix('uniform_').removesuffix('_months'))
                full_available=bool(full_start<=day-pd.DateOffset(months=months)); nominal=f'{months} calendar months'
                full_reason='archive_left_boundary_covered' if full_available else 'archive_starts_inside_nominal_window'
            for fixture in fixtures_today.itertuples(index=False):
                home=str(fixture.home); away=str(fixture.away)
                pred_key=(key,home,away) if key else None
                if fit_error:
                    status='empty_positive_support' if not len(supported) else 'fit_failed'
                    error=fit_error; ph=pdn=pa=mass=np.nan; pred_runtime=0.0
                elif pred_key in forecast_cache:
                    ph,pdn,pa,mass,error,status,pred_runtime=forecast_cache.pop(pred_key)
                    forecast_cache[pred_key]=(ph,pdn,pa,mass,error,status,pred_runtime); forecast_reuse+=1
                else:
                    t1=time.perf_counter(); error=''; status='ok'; ph=pdn=pa=mass=np.nan
                    try:
                        raw=model.predict(home,away,max_goals=MAX_GOALS,normalize=False)
                        grid=np.asarray(raw.grid,dtype=float); mass=float(grid.sum())
                        if not np.isfinite(grid).all() or (grid<0).any() or mass<=0 or mass>1+1e-6:
                            raise ValueError('Invalid unnormalized score probability grid')
                        normalized=model.predict(home,away,max_goals=MAX_GOALS,normalize=True)
                        probs=np.asarray(normalized.home_draw_away,dtype=float)
                        if probs.shape!=(3,) or not np.isfinite(probs).all() or (probs<0).any() or (probs>1).any() or not np.isclose(probs.sum(),1,atol=1e-10,rtol=0):
                            raise ValueError('Invalid normalized H/D/A probabilities')
                        ph,pdn,pa=map(float,probs)
                    except Exception as exc:
                        status='prediction_failed'; error=f'{type(exc).__name__}: {exc}'[:500]
                    pred_runtime=time.perf_counter()-t1; predict_seconds+=pred_runtime
                    if pred_key:
                        forecast_cache[pred_key]=(ph,pdn,pa,mass,error,status,pred_runtime)
                        if len(forecast_cache)>50000: forecast_cache.popitem(last=False)
                n_home=counts.get(home,0); n_away=counts.get(away,0)
                row=dict(gender=fixture.gender,competition_code=fixture.code,competition=fixture.competition,
                    cycle=str(fixture.cycle),stage=task['stage'],cycle_status=task['cycle_status'].get(str(fixture.cycle),''),
                    configuration_id=cid,prediction_date=day.date().isoformat(),fixture_key=str(fixture.match_key),
                    home_team=home,away_team=away,home_goals=int(fixture.hg),away_goals=int(fixture.ag),
                    observed_outcome=result_outcome(int(fixture.hg),int(fixture.ag)),p_home=ph,p_draw=pdn,p_away=pa,
                    raw_grid_mass=mass,status=status,error=error,training_input_rows=len(hist),training_matches=len(supported),
                    optimizer_iterations=opt_iterations,optimizer_success=opt_success,
                    zero_weight_rows_excluded=len(hist)-len(supported),nominal_window_length=nominal,
                    oldest_positive_match_age_days=int(ages.max()) if len(ages) else np.nan,
                    newest_positive_match_age_days=int(ages.min()) if len(ages) else np.nan,
                    realized_positive_history_span_days=int(ages.max()-ages.min()) if len(ages) else np.nan,
                    training_last_date=supported.date.max().date().isoformat() if len(supported) else '',
                    full_window_available=full_available,full_window_basis=full_reason,
                    home_training_observations=n_home,away_training_observations=n_away,
                    home_team_ess=team_ess.get(home,0.0),away_team_ess=team_ess.get(away,0.0),
                    competition_weighted_ess=comp_ess,prediction_team_cold_starts=int(n_home==0)+int(n_away==0),
                    positive_weight_teams=len(counts),positive_input_fingerprint=ip,weighted_fit_fingerprint=fp,
                    fit_cache_key=key,fit_cache_reused=did_fit_reuse,
                    fit_runtime_seconds=fit_runtime,prediction_runtime_seconds=pred_runtime)
                records.append(row)
    frame=pd.DataFrame(records)
    if len(frame)!=len(targets)*len(cfgs): raise RuntimeError(f'Forecast row conservation failed for {task["code"]}')
    last=pd.to_datetime(frame.training_last_date,errors='coerce')
    dates=pd.to_datetime(frame.prediction_date,errors='raise')
    if (last.notna() & (last>=dates)).any():
        raise RuntimeError('Temporal integrity failure')
    destination=Path(task['output_file']); atomic_csv(frame,destination)
    return {'stage':task['stage'],'gender':task['gender'],'competition_code':task['code'],
        'forecast_rows':len(frame),'expected_forecast_rows':len(targets)*len(cfgs),
        'fit_requests':fit_requests,'unique_fit_jobs':fits,'fit_cache_reuse_hits':fit_reuse,
        'prediction_cache_reuse_hits':forecast_reuse,'fit_runtime_seconds':fit_seconds,
        'prediction_runtime_seconds':predict_seconds,'file_sha256':sha256_file(destination),'status':'complete'}


def fixture_metric_arrays(frame:pd.DataFrame) -> pd.DataFrame:
    good=frame[frame.status.eq('ok')].copy()
    if good.empty:
        good['log_loss_case']=pd.Series(dtype=float); good['rps_case']=pd.Series(dtype=float); return good
    p=good[['p_home','p_draw','p_away']].to_numpy(dtype=float)
    label=good.observed_outcome.map({'H':0,'D':1,'A':2}).to_numpy(dtype=int)
    with np.errstate(divide='ignore'):
        good['log_loss_case']=-np.log(p[np.arange(len(good)),label])
    observed=np.eye(3)[label]
    good['rps_case']=np.sum((np.cumsum(p,axis=1)[:,:2]-np.cumsum(observed,axis=1)[:,:2])**2,axis=1)/2
    return good


def score_group(frame:pd.DataFrame) -> dict:
    if frame.empty: return {'fixtures':0,'log_loss':np.nan,'rps':np.nan}
    return {'fixtures':len(frame),'log_loss':float(frame.log_loss_case.mean()),'rps':float(frame.rps_case.mean())}


def atomic_write_frame(df:pd.DataFrame,path:Path,fmt='parquet') -> None:
    path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_name(path.stem+'.tmp'+path.suffix)
    df=df.copy()
    numeric=('home_goals','away_goals','p_home','p_draw','p_away','raw_grid_mass','training_input_rows','training_matches',
        'zero_weight_rows_excluded','oldest_positive_match_age_days','newest_positive_match_age_days',
        'realized_positive_history_span_days','home_training_observations','away_training_observations','home_team_ess',
        'away_team_ess','competition_weighted_ess','prediction_team_cold_starts','positive_weight_teams',
        'optimizer_iterations','fit_runtime_seconds','prediction_runtime_seconds')
    for col in numeric:
        if col in df: df[col]=pd.to_numeric(df[col],errors='coerce')
    if fmt=='parquet': df.to_parquet(tmp,index=False,compression='zstd')
    else: df.to_csv(tmp,index=False,lineterminator='\n')
    with tmp.open('rb') as f: os.fsync(f.fileno())
    os.replace(tmp,path)


def aggregate_outputs(validation:pd.DataFrame,oos:pd.DataFrame,selection:pd.DataFrame,expected_counts:dict) -> dict:
    OUT.mkdir(parents=True,exist_ok=True); FIGURES.mkdir(parents=True,exist_ok=True)
    val_path=OUT/'validation_predictions.parquet'; oos_path=OUT/'oos_predictions.parquet'
    atomic_write_frame(validation,val_path); atomic_write_frame(oos,oos_path)
    # Full-denominator coverage and failure reasons, by gender/competition/season/config.
    cov=(oos.groupby(['gender','competition_code','competition','cycle','configuration_id'],dropna=False)
         .agg(expected_fixtures=('fixture_key','size'),successful=('status',lambda x:int((x=='ok').sum())),
              failed_fits=('status',lambda x:int((x=='fit_failed').sum())),empty_support=('status',lambda x:int((x=='empty_positive_support').sum())),
              prediction_failures=('status',lambda x:int((x=='prediction_failed').sum())),
              full_window_available_fixtures=('full_window_available','sum')).reset_index())
    cov['coverage_pct']=100*cov.successful/cov.expected_fixtures
    cov.to_csv(OUT/'oos_coverage_by_competition_season_configuration.csv',index=False)
    gender_cov=(oos.groupby(['gender','configuration_id']).status.agg(
        expected_fixtures='size',successful=lambda x:int(x.eq('ok').sum()),
        failed_fits=lambda x:int(x.eq('fit_failed').sum()),empty_support=lambda x:int(x.eq('empty_positive_support').sum()),
        prediction_failures=lambda x:int(x.eq('prediction_failed').sum())).reset_index())
    gender_cov['coverage_pct']=100*gender_cov.successful/gender_cov.expected_fixtures
    gender_cov.to_csv(OUT/'oos_coverage_by_gender_configuration.csv',index=False)
    failure=(oos[oos.status.ne('ok')].groupby(['gender','competition_code','competition','cycle','configuration_id','status','error'],dropna=False)
             .size().reset_index(name='failed_forecast_rows'))
    failure.to_csv(OUT/'oos_failure_reasons.csv',index=False)
    # Requested training/team/ESS diagnostics are retained at fixture level and aggregated here.
    diagnostic_source=pd.concat([validation.assign(stage='initial_validation'),oos.assign(stage='out_of_sample')],ignore_index=True)
    diagnostic=(diagnostic_source.groupby(['gender','competition_code','competition','cycle','stage','configuration_id'],dropna=False)
        .agg(candidate_fixtures=('fixture_key','size'),training_matches_min=('training_matches','min'),
             training_matches_median=('training_matches','median'),training_matches_max=('training_matches','max'),
             positive_team_count_max=('positive_weight_teams','max'),competition_ess_min=('competition_weighted_ess','min'),
             competition_ess_median=('competition_weighted_ess','median'),competition_ess_max=('competition_weighted_ess','max'),
             home_team_observations_median=('home_training_observations','median'),away_team_observations_median=('away_training_observations','median'),
             home_team_ess_median=('home_team_ess','median'),away_team_ess_median=('away_team_ess','median'),
             cold_start_fixture_slots=('prediction_team_cold_starts','sum'),full_window_available_fixtures=('full_window_available','sum')).reset_index())
    diagnostic.to_csv(OUT/'historical_depth_team_ess_diagnostics_by_competition_season.csv',index=False)

    oos_scored=fixture_metric_arrays(oos)
    # Configuration scores: own successful denominator and seven-window common denominator.
    rows=[]
    for gender,gg in oos_scored.groupby('gender',sort=True):
        wide=gg.pivot(index=['competition_code','competition','cycle','fixture_key'],columns='configuration_id',values=['log_loss_case','rps_case'])
        all_common=wide.dropna(subset=[(m,c) for m in ('log_loss_case','rps_case') for c in WINDOW_IDS])
        for cohort,source in [('configuration_successful',gg),('seven_window_common',all_common.melt if False else gg)]:
            if cohort=='configuration_successful':
                sub=source
            else:
                common_keys=set(all_common.index.tolist())
                mask=source.apply(lambda r:(r.competition_code,r.competition,r.cycle,r.fixture_key) in common_keys,axis=1)
                sub=source[mask]
            for cid,g in sub.groupby('configuration_id',sort=False):
                by_comp=g.groupby(['competition_code','competition'],sort=True).agg(log_loss=('log_loss_case','mean'),rps=('rps_case','mean'),fixtures=('fixture_key','size'))
                rows.append(dict(gender=gender,cohort=cohort,configuration_id=cid,aggregation='match_weighted',
                    fixtures=len(g),competitions=g.competition_code.nunique(),log_loss=float(g.log_loss_case.mean()),rps=float(g.rps_case.mean())))
                if len(by_comp): rows.append(dict(gender=gender,cohort=cohort,configuration_id=cid,aggregation='equal_competition',
                    fixtures=len(g),competitions=len(by_comp),log_loss=float(by_comp.log_loss.mean()),rps=float(by_comp.rps.mean())))
    pd.DataFrame(rows).to_csv(OUT/'oos_performance_summary.csv',index=False)

    # Pairwise common samples, exact fixture key intersection for each of 21 pairs.
    pair_rows=[]; pair_comp_rows=[]; order=WINDOW_IDS
    for gender,g in oos_scored.groupby('gender',sort=True):
        p=g.pivot(index=['competition_code','competition','cycle','fixture_key'],columns='configuration_id',values=['log_loss_case','rps_case'])
        for i in range(len(order)):
            for j in range(i+1,len(order)):
                ref,cand=order[i],order[j]
                needed=[('log_loss_case',ref),('log_loss_case',cand),('rps_case',ref),('rps_case',cand)]
                common=p.dropna(subset=needed).reset_index()
                pairs=[]
                for _,r in common.iterrows():
                    pairs.append((r[('competition_code','')],r[('competition','')],r[('cycle','')],r[('fixture_key','')],
                        float(r[('log_loss_case',ref)]-r[('log_loss_case',cand)]),
                        float(r[('rps_case',ref)]-r[('rps_case',cand)])))
                q=pd.DataFrame(pairs,columns=['competition_code','competition','cycle','fixture_key','ll_diff','rps_diff'])
                if len(q):
                    comp=q.groupby(['competition_code','competition'],sort=True).agg(fixtures=('fixture_key','size'),ll=('ll_diff','mean'),rps=('rps_diff','mean')).reset_index()
                    for r in comp.itertuples(index=False): pair_comp_rows.append(dict(gender=gender,reference_configuration=ref,candidate_configuration=cand,
                       competition_code=r.competition_code,competition=r.competition,fixtures=int(r.fixtures),log_loss_reference_minus_candidate=r.ll,
                       rps_reference_minus_candidate=r.rps,is_fixed_vs_expanding=(cand=='uniform_expanding' or ref=='uniform_expanding')))
                    pair_rows.append(dict(gender=gender,reference_configuration=ref,candidate_configuration=cand,common_fixtures=len(q),
                       eligible_competitions=len(comp),log_loss_reference_minus_candidate_match_weighted=q.ll_diff.mean(),
                       rps_reference_minus_candidate_match_weighted=q.rps_diff.mean(),
                       log_loss_reference_minus_candidate_equal_competition=comp.ll.mean(),
                       rps_reference_minus_candidate_equal_competition=comp.rps.mean(),
                       is_fixed_vs_expanding=(cand=='uniform_expanding' or ref=='uniform_expanding')))
                else:
                    pair_rows.append(dict(gender=gender,reference_configuration=ref,candidate_configuration=cand,common_fixtures=0,eligible_competitions=0,
                       log_loss_reference_minus_candidate_match_weighted=np.nan,rps_reference_minus_candidate_match_weighted=np.nan,
                       log_loss_reference_minus_candidate_equal_competition=np.nan,rps_reference_minus_candidate_equal_competition=np.nan,
                       is_fixed_vs_expanding=(cand=='uniform_expanding' or ref=='uniform_expanding')))
    pd.DataFrame(pair_rows).to_csv(OUT/'oos_pairwise_window_contrasts.csv',index=False)
    pd.DataFrame(pair_comp_rows).to_csv(OUT/'oos_pairwise_competition_contrasts.csv',index=False)
    pair_df=pd.DataFrame(pair_rows)
    pair_df[pair_df.is_fixed_vs_expanding].to_csv(OUT/'oos_fixed_windows_vs_expanding.csv',index=False)

    # Selected window versus expanding uses each competition's frozen validation winner.
    selected_rows=[]
    selected_map={(r.gender,r.competition_code):r.selected_configuration for r in selection.itertuples() if r.selection_status=='selected'}
    for gender,g in oos_scored.groupby('gender',sort=True):
        for (code,comp),c in g.groupby(['competition_code','competition'],sort=True):
            cid=selected_map.get((gender,code),'')
            if not cid: continue
            z=c[c.configuration_id.isin([cid,'uniform_expanding'])]
            p=z.pivot(index=['cycle','fixture_key'],columns='configuration_id',values=['log_loss_case','rps_case'])
            if cid not in p['log_loss_case'] or 'uniform_expanding' not in p['log_loss_case']: continue
            common=p.dropna(subset=[('log_loss_case',cid),('log_loss_case','uniform_expanding'),('rps_case',cid),('rps_case','uniform_expanding')])
            if common.empty: continue
            llref=common[('log_loss_case','uniform_expanding')]-common[('log_loss_case',cid)]
            rr=common[('rps_case','uniform_expanding')]-common[('rps_case',cid)]
            selected_rows.append(dict(gender=gender,competition_code=code,competition=comp,selected_configuration=cid,
                common_fixtures=len(common),selected_log_loss=float(common[('log_loss_case',cid)].mean()),
                expanding_log_loss=float(common[('log_loss_case','uniform_expanding')].mean()),
                log_loss_expanding_minus_selected=float(llref.mean()),selected_rps=float(common[('rps_case',cid)].mean()),
                expanding_rps=float(common[('rps_case','uniform_expanding')].mean()),rps_expanding_minus_selected=float(rr.mean())))
    selected_comp=pd.DataFrame(selected_rows)
    selected_comp.to_csv(OUT/'oos_validation_selected_vs_expanding_by_competition.csv',index=False)
    select_aggregate=[]
    if len(selected_comp):
        for gender,g in selected_comp.groupby('gender'):
            select_aggregate.append(dict(gender=gender,eligible_competitions=len(g),common_fixtures=int(g.common_fixtures.sum()),
                log_loss_expanding_minus_selected_equal_competition=g.log_loss_expanding_minus_selected.mean(),
                rps_expanding_minus_selected_equal_competition=g.rps_expanding_minus_selected.mean(),
                log_loss_expanding_minus_selected_match_weighted=np.average(g.log_loss_expanding_minus_selected,weights=g.common_fixtures),
                rps_expanding_minus_selected_match_weighted=np.average(g.rps_expanding_minus_selected,weights=g.common_fixtures)))
    pd.DataFrame(select_aggregate).to_csv(OUT/'oos_validation_selected_vs_expanding_summary.csv',index=False)

    # Season-specific descriptive scores, retaining both individual and all-window common cohorts.
    season_rows=[]
    for (gender,code,comp,cycle),g in oos_scored.groupby(['gender','competition_code','competition','cycle'],sort=True):
        p=g.pivot(index='fixture_key',columns='configuration_id',values=['log_loss_case','rps_case'])
        common=p.dropna(subset=[(m,c) for m in ('log_loss_case','rps_case') for c in WINDOW_IDS])
        common_keys=set(common.index)
        for cid,c in g.groupby('configuration_id',sort=False):
            for cohort,sc in [('configuration_successful',c),('seven_window_common',c[c.fixture_key.isin(common_keys)])]:
                s=score_group(sc)
                season_rows.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,
                    configuration_id=cid,cohort=cohort,fixtures=s['fixtures'],log_loss=s['log_loss'],rps=s['rps']))
    pd.DataFrame(season_rows).to_csv(OUT/'oos_season_level_performance.csv',index=False)

    # All-window common sample totals per gender/competition and coverage denominators.
    inter=[]
    for (gender,code,comp,cycle),g in oos.groupby(['gender','competition_code','competition','cycle'],sort=True):
        status=g.pivot(index='fixture_key',columns='configuration_id',values='status')
        good=status.dropna(subset=WINDOW_IDS)
        good=good[(good[WINDOW_IDS]=='ok').all(axis=1)]
        inter.append(dict(gender=gender,competition_code=code,competition=comp,cycle=cycle,
            intersection='all_seven_windows',candidate_fixtures=g.fixture_key.nunique(),
            successful_common_fixtures=len(good),shared_pct_of_candidates=100*len(good)/g.fixture_key.nunique() if g.fixture_key.nunique() else np.nan))
    inter_df=pd.DataFrame(inter)
    totals=(inter_df.groupby('gender').agg(candidate_fixtures=('candidate_fixtures','sum'),
        successful_common_fixtures=('successful_common_fixtures','sum'),competitions=('competition_code','nunique')).reset_index())
    totals['cycle']='all_oos_cycles'; totals['competition_code']=''; totals['competition']=''; totals['intersection']='all_seven_windows'
    totals['shared_pct_of_candidates']=100*totals.successful_common_fixtures/totals.candidate_fixtures
    pd.concat([inter_df,totals[inter_df.columns]],ignore_index=True).to_csv(OUT/'oos_seven_window_intersection_summary.csv',index=False)

    # Descriptive figures, using common fixtures only.
    common_rows=[]
    for gender,g in oos_scored.groupby('gender'):
        wide=g.pivot(index=['competition_code','competition','cycle','fixture_key'],columns='configuration_id',values='log_loss_case')
        common=wide.dropna(subset=WINDOW_IDS)
        for cid in WINDOW_IDS:
            vals=common[cid].reset_index(name='log_loss_case'); vals['gender']=gender; vals['configuration_id']=cid
            common_rows.append(vals)
    cf=pd.concat(common_rows,ignore_index=True) if common_rows else pd.DataFrame()
    fig,ax=plt.subplots(figsize=(11,5.5))
    if len(cf):
        summary=cf.groupby(['gender','configuration_id']).log_loss_case.mean().reset_index()
        x=np.arange(len(WINDOW_IDS)); width=.36
        for idx,gender in enumerate(['men','women']):
            sub=summary[summary.gender.eq(gender)].set_index('configuration_id').reindex(WINDOW_IDS)
            ax.bar(x+(idx-.5)*width,sub.log_loss_case,width=width,label=gender.title())
        ax.set_xticks(x,['3 mo','6 mo','12 mo','18 mo','24 mo','36 mo','Expanding'])
        ax.set_ylabel('Log Loss (lower is better)'); ax.set_title('OOS Log Loss on each gender stratum’s seven-window common sample')
        ax.legend(frameon=False); ax.spines[['top','right']].set_visible(False); fig.tight_layout()
        fig.savefig(FIGURES/'oos_log_loss_seven_window_common.png',dpi=180); plt.close(fig)
    coverage=(oos.groupby(['gender','configuration_id']).status.apply(lambda x:100*x.eq('ok').sum()/len(x)).unstack(0).reindex(WINDOW_IDS))
    coverage.index=[{'uniform_3_months':'3 months','uniform_6_months':'6 months','uniform_12_months':'12 months',
        'uniform_18_months':'18 months','uniform_24_months':'24 months','uniform_36_months':'36 months',
        'uniform_expanding':'Expanding'}[x] for x in coverage.index]
    fig,ax=plt.subplots(figsize=(11,5.5)); coverage.plot(kind='bar',ax=ax,color=['#4c78a8','#f58518'])
    ax.set_ylabel('Successful forecasts / candidate fixtures (%)'); ax.set_ylim(0,100); ax.set_title('Full-denominator OOS prediction coverage')
    ax.set_xlabel('Training window'); ax.set_xticklabels(['3 mo','6 mo','12 mo','18 mo','24 mo','36 mo','Expanding'],rotation=0)
    ax.spines[['top','right']].set_visible(False); fig.tight_layout(); fig.savefig(FIGURES/'oos_prediction_coverage.png',dpi=180); plt.close(fig)

    return {'validation_rows':len(validation),'oos_rows':len(oos),'selection_rows':len(selection),
            'selected_competitions':int(selection.selection_status.eq('selected').sum()),
            'selection_unavailable':int(selection.selection_status.ne('selected').sum()),
            'oos_successful_rows':int(oos.status.eq('ok').sum()),
            'oos_failure_rows':int(oos.status.ne('ok').sum()),'expected_counts':expected_counts}


def read_stage_parts(cache_dir:Path,stage:str,codes:list[str]) -> pd.DataFrame:
    frames=[]
    string_cols={c:'string' for c in ('gender','competition_code','competition','cycle','stage','cycle_status',
        'configuration_id','prediction_date','fixture_key','home_team','away_team','observed_outcome','status','error',
        'nominal_window_length','full_window_basis','training_last_date','positive_input_fingerprint',
        'weighted_fit_fingerprint','fit_cache_key','optimizer_iterations')}
    for code in codes:
        p=cache_dir/f'{stage}_{code}.csv'
        if not p.is_file(): raise RuntimeError(f'Missing atomic competition checkpoint {p}')
        frames.append(pd.read_csv(p,keep_default_na=False,dtype=string_cols))
    return pd.concat(frames,ignore_index=True) if frames else pd.DataFrame()


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument('--scratch-dir',type=Path,default=Path('/private/tmp/study5_task31_v1_0_0'))
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args()
    if args.workers!=2: raise ValueError('Task 31 execution starts with the registered benchmark recommendation: two workers')
    t0=time.perf_counter(); scientific=verify_scientific_manifest()
    cfg=json.loads(CONFIG_PATH.read_text()); roles=pd.read_csv(V1/'competition_cycle_role_matrix.csv',keep_default_na=False)
    fpd=pd.read_csv(V02/'training_history_fingerprints.csv',keep_default_na=False)
    fixtures=load_fixtures(); fixtures['date']=pd.to_datetime(fixtures.date,errors='raise').dt.normalize()
    fixtures['cycle']=fixtures.cycle.map(canonical_cycle)
    roles['cycle']=roles.cycle.map(canonical_cycle)
    role_lookup={(r.gender,r.competition_code,r.cycle):r for r in roles.itertuples(index=False)}
    fpd['prediction_date']=fpd.prediction_date.astype(str)
    fpd_map={(r.gender,r.competition_code,r.prediction_date,r.configuration_id):r._asdict() for r in fpd.itertuples(index=False)}
    configs=pd.read_csv(V1/'experimental_configuration_matrix.csv',keep_default_na=False)
    found=set(configs.configuration_id)&set(WINDOW_IDS)
    if found!=set(WINDOW_IDS): raise RuntimeError('Seven uniform configurations do not match frozen matrix')
    oos_fold_n=int(roles.proposed_role.eq('out_of_sample').sum())
    validation_comp_n=int(roles.proposed_role.eq('initial_validation').sum())
    if len(roles[roles.proposed_role.eq('warmup')].groupby(['gender','competition_code']))!=38 or validation_comp_n!=38 or oos_fold_n!=144:
        raise RuntimeError('Frozen 38 competition/144 fold eligibility no longer matches')
    target_rows=fixtures.merge(roles[['gender','competition_code','cycle','cycle_status','proposed_role','candidate_result_fixtures']],
       left_on=['gender','code','cycle'],right_on=['gender','competition_code','cycle'],how='inner',validate='many_to_one')
    target_rows=target_rows[target_rows.proposed_role.isin(['initial_validation','out_of_sample'])].copy()
    actual_cycles=target_rows.groupby(['gender','competition_code','cycle']).size().to_dict()
    for r in roles[roles.proposed_role.isin(['initial_validation','out_of_sample'])].itertuples(index=False):
        actual=int(actual_cycles.get((r.gender,r.competition_code,r.cycle),0))
        if actual!=int(r.candidate_result_fixtures):
            raise RuntimeError(f'Candidate fixture mismatch {r.gender} {r.competition_code} {r.cycle}: {actual} vs {r.candidate_result_fixtures}')
    target_dates=target_rows.groupby(['gender','code','date']).size().reset_index(name='fixture_count')
    # Verify a frozen fingerprint inventory globally; each actual fit task recomputes and compares its exact fingerprint before fit.
    mismatches=[]; requests=0
    comp_map={(g,c):d.sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
              for (g,c),d in fixtures.groupby(['gender','code'],sort=True)}
    for data in comp_map.values():
        data['_payload']=[('\x1f'.join([str(r.match_key),str(r.home),str(r.away),str(int(r.hg)),str(int(r.ag)),
                           pd.Timestamp(r.date).date().isoformat()])).encode() for r in data.itertuples(index=False)]
    for date_row in target_dates.itertuples(index=False):
        day=pd.Timestamp(date_row.date).date().isoformat()
        for cid in WINDOW_IDS:
            if (date_row.gender,date_row.code,day,cid) not in fpd_map:
                mismatches.append((date_row.gender,date_row.code,day,cid,'missing frozen fingerprint row'))
            requests+=1
    if mismatches: raise RuntimeError(f'Frozen fingerprint inventory incomplete ({len(mismatches)}): {mismatches[:3]}')
    expected={'validation_fixtures':int(target_rows.proposed_role.eq('initial_validation').sum()),
              'oos_fixtures':int(target_rows.proposed_role.eq('out_of_sample').sum()),
              'validation_forecast_rows':int(target_rows.proposed_role.eq('initial_validation').sum())*7,
              'oos_forecast_rows':int(target_rows.proposed_role.eq('out_of_sample').sum())*7,
              'candidate_oos_folds':oos_fold_n,'fingerprint_date_configuration_rows_inventory_checked':requests,
              'fingerprint_recomputed_and_compared_per_task_before_fit':True}
    preflight={'scientific_manifest_verification':scientific,'expected':expected,
        'source_match_rows':len(fixtures),'preflight_check_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
        'model_spec_fingerprint':model_spec_fingerprint(),'worker_count':2,'cache_path':str(args.scratch_dir),
        'benchmark_amendment_verified_separately':True,'status':'PASS'}
    if args.preflight_only:
        print(json.dumps(preflight,indent=2,default=str)); return 0
    args.scratch_dir.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    atomic_json(OUT/'execution_preflight_manifest.json',preflight)
    role_comp=roles[roles.proposed_role.isin(['initial_validation','out_of_sample'])]
    stage_summaries=[]
    stage_outputs={}
    for stage_name,role_name in [('validation','initial_validation'),('oos','out_of_sample')]:
        comp_jobs=[]
        selected_roles=role_comp[role_comp.proposed_role.eq(role_name)]
        for key,rgroup in selected_roles.groupby(['gender','competition_code'],sort=True):
            gender,code=key; comp=comp_map[key]
            cycles=set(rgroup.cycle)
            target=target_rows[(target_rows.gender.eq(gender))&(target_rows.code.eq(code))&target_rows.cycle.isin(cycles)].copy()
            cycle_status={str(r.cycle):str(r.cycle_status) for r in rgroup.itertuples(index=False)}
            frows={(cid,day):fpd_map[(gender,code,day,cid)] for cid in WINDOW_IDS
                   for day in target.date.drop_duplicates().map(lambda x:pd.Timestamp(x).date().isoformat())}
            out_file=args.scratch_dir/f'{stage_name}_{code}.csv'
            comp_jobs.append(dict(stage=stage_name,gender=gender,code=code,competition_data=comp,target_data=target,
                cycle_status=cycle_status,config_ids=WINDOW_IDS,fingerprint_rows=frows,
                model_spec_fingerprint=preflight['model_spec_fingerprint'],output_file=str(out_file)))
        missing=[]
        for job in comp_jobs:
            p=Path(job['output_file']); side=p.with_suffix('.json')
            task_sig=sha_bytes((scientific['manifest_sha256']+TASK_SIGNATURE_SOURCE_SHA256+stage_name+job['code']+preflight['model_spec_fingerprint']+
                str(len(job['target_data']))+','.join(WINDOW_IDS)).encode())
            valid=False
            if p.is_file() and side.is_file():
                old=json.loads(side.read_text()); valid=old.get('task_signature')==task_sig and old.get('file_sha256')==sha256_file(p)
            if valid: continue
            job['task_signature']=task_sig; missing.append(job)
        stage_start=time.perf_counter(); results=[]
        if missing:
            with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
                futures={pool.submit(execute_competition,j):j for j in missing}
                completed=0
                for future in concurrent.futures.as_completed(futures):
                    result=future.result(); job=futures[future]; side=Path(job['output_file']).with_suffix('.json')
                    result.update(task_signature=job['task_signature'])
                    atomic_json(side,result); completed+=1
                    print(f'{stage_name}: {completed}/{len(missing)} new competition checkpoints complete ({job["code"]})',flush=True)
        # Include already checkpointed stage files in per-phase execution metadata.
        for job in comp_jobs:
            side=Path(job['output_file']).with_suffix('.json')
            if side.is_file(): results.append(json.loads(side.read_text()))
        stage_outputs[stage_name]=read_stage_parts(args.scratch_dir,stage_name,sorted(selected_roles.competition_code.unique()))
        stage_summaries.append(dict(stage=stage_name,elapsed_seconds=time.perf_counter()-stage_start,
            competition_checkpoints=len(results),resumed_checkpoints=len(comp_jobs)-len(missing),
            fit_requests=sum(int(x.get('fit_requests',0)) for x in results),unique_fit_jobs=sum(int(x.get('unique_fit_jobs',0)) for x in results),
            fit_cache_reuse_hits=sum(int(x.get('fit_cache_reuse_hits',0)) for x in results),
            prediction_cache_reuse_hits=sum(int(x.get('prediction_cache_reuse_hits',0)) for x in results),
            fit_runtime_seconds=sum(float(x.get('fit_runtime_seconds',0)) for x in results),
            prediction_runtime_seconds=sum(float(x.get('prediction_runtime_seconds',0)) for x in results),
            forecast_rows=len(stage_outputs[stage_name])))
        if stage_name=='validation':
            # Persist validation forecast artifact before any OOS result is summarized.
            atomic_write_frame(stage_outputs['validation'],OUT/'validation_predictions.parquet')
            # Selection and subsequent OOS aggregation live in aggregate_outputs; separate boundary is explicit below.
            # Use a validation-only selection helper so no OOS file is read or scored here.
            validation=stage_outputs['validation']
            val_scored=fixture_metric_arrays(validation); selections=[]
            tol=float(cfg['selection']['log_loss_tie_tolerance'])
            for (gender,code,comp),g in validation.groupby(['gender','competition_code','competition'],sort=True):
                pivot=g[g.status.eq('ok')].pivot(index='fixture_key',columns='configuration_id',values='observed_outcome')
                successes=g[g.status.eq('ok')].pivot(index='fixture_key',columns='configuration_id',values='status')
                metric=val_scored[(val_scored.gender.eq(gender))&(val_scored.competition_code.eq(code))]
                losses=metric.pivot(index='fixture_key',columns='configuration_id',values='log_loss_case')
                common_keys=set(losses.dropna(subset=WINDOW_IDS).index)
                denom=int(g.fixture_key.nunique()); n=len(common_keys)
                eligible=n>=40 and (n/denom if denom else 0)>=.8
                vals={cid:float(losses.loc[list(common_keys),cid].mean()) for cid in WINDOW_IDS} if eligible else {cid:np.nan for cid in WINDOW_IDS}
                if eligible:
                    finite=[x for x in vals.values() if np.isfinite(x)]
                    if finite:
                        best=min(finite); tied=[cid for cid,v in vals.items() if np.isfinite(v) and abs(v-best)<=tol]
                        selected=next((x for x in TIE_ORDER if x in tied),''); status='selected' if selected else 'unavailable_nonfinite_selection'
                    else: selected=''; status='unavailable_nonfinite_selection'
                else: selected=''; status='unavailable_40_80'
                selections.append(dict(gender=gender,competition_code=code,competition=comp,
                    validation_cycle=str(g.cycle.iloc[0]),candidate_validation_fixtures=denom,
                    successful_common_fixtures=n,successful_common_fraction=n/denom if denom else np.nan,
                    selection_status=status,selected_configuration=selected,
                    selection_sensitivity_100_status='selected_100' if selected and n>=100 else ('unavailable_100' if selected else status),
                    selection_sensitivity_100_configuration=selected if selected and n>=100 else '',tie_tolerance=tol,
                    tie_break_order=';'.join(TIE_ORDER),**{f'common_log_loss_{cid}':vals[cid] for cid in WINDOW_IDS}))
            selection=pd.DataFrame(selections).sort_values(['gender','competition_code'])
            select_path=OUT/'fixed_uniform_window_selection_manifest.csv'; atomic_write_frame(selection,select_path,fmt='csv')
            selection_meta={'protocol_version':'1.0.0','selection_frozen_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
                'validation_prediction_sha256':sha256_file(OUT/'validation_predictions.parquet'),
                'selection_manifest_sha256':sha256_file(select_path),'rows':len(selection),
                'selected_competitions':int(selection.selection_status.eq('selected').sum()),
                'unavailable_competitions':int(selection.selection_status.ne('selected').sum()),
                'selection_sensitivity_100_competitions':int(selection.selection_sensitivity_100_status.eq('selected_100').sum()),
                'selection_metric':'validation Log Loss on seven-window successful fixture intersection',
                'primary_adequacy':'at least 40 common successful fixtures and at least 80% of candidate validation fixtures',
                'tie_tolerance':tol,'tie_preference':TIE_ORDER,'oos_results_used':False}
            atomic_json(OUT/'fixed_uniform_window_selection_manifest.json',selection_meta)
            print(f'Persisted validation selection manifest before OOS: {selection_meta["selected_competitions"]} selected, {selection_meta["unavailable_competitions"]} unavailable',flush=True)
    # OOS summary is intentionally called only after both phase checkpoint sets and selection manifest exist.
    selection=pd.read_csv(OUT/'fixed_uniform_window_selection_manifest.csv',keep_default_na=False)
    selection['common_log_loss_uniform_expanding']=pd.to_numeric(selection['common_log_loss_uniform_expanding'],errors='coerce')
    summary=aggregate_outputs(stage_outputs['validation'],stage_outputs['oos'],selection,expected)
    stage_df=pd.DataFrame(stage_summaries); stage_df.to_csv(OUT/'execution_runtime_summary.csv',index=False)
    report={'protocol_version':'1.0.0','experiment':'A historical depth','status':'completed',
       'started_utc':preflight['preflight_check_utc'],'finished_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
       'elapsed_seconds_including_preflight_and_summaries':time.perf_counter()-t0,'workers':2,'scratch_dir':str(args.scratch_dir),
       'scientific_manifest_verification':scientific,'expected_counts':expected,'stage_execution':stage_summaries,
       'selection_manifest_sha256':sha256_file(OUT/'fixed_uniform_window_selection_manifest.csv'),
       'oos_started_after_selection_persisted':True,'summary':summary,
       'failed_model_fits_retried':False,'protocol_or_config_changed':False}
    atomic_json(OUT/'execution_report.json',report)
    artifact_manifest={'protocol_version':'1.0.0','generated_utc':report['finished_utc'],'artifacts':[]}
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name!='artifact_integrity_manifest.json']
    paths += [p for p in FIGURES.iterdir() if p.is_file()]
    for p in sorted(paths): artifact_manifest['artifacts'].append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha256_file(p)})
    atomic_json(OUT/'artifact_integrity_manifest.json',artifact_manifest)
    print(json.dumps(report,indent=2,default=str)); return 0


if __name__=='__main__': raise SystemExit(main())
