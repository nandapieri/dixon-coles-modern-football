"""Validation-only Study 5 technical fit benchmark; never predicts or scores fixtures."""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

# Bound BLAS before importing NumPy/SciPy/penaltyblog in spawned workers.
for _key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_key] = '1'
os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'study5_mpl_cache'))

import numpy as np
import pandas as pd
import psutil
import penaltyblog
from penaltyblog.models import DixonColesGoalModel
from threadpoolctl import threadpool_limits

from scripts.study5_short_window_audit import load_fixtures

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / 'config/study5_protocol_v1.0.0.json'
V1_DIR = ROOT / 'results/tables/study5_research_protocol/v1.0.0'
OUT_DIR = V1_DIR / 'runtime_benchmark'
DEFAULT_SCRATCH = Path(tempfile.gettempdir()) / 'study5_runtime_benchmark_v1_0_0'
FIT_OPTIONS = {'maxiter': 1000, 'ftol': 1e-8}
DOMAIN = b'dixon-coles-study5-fit-cache-v1.0.0\n'


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def cycle_year(value: str) -> int:
    return int(str(value).strip().replace('-', '/')[:4])


def config_weight(history: pd.DataFrame, config: dict, prediction_date: pd.Timestamp, target_cycle: str) -> np.ndarray:
    dates = pd.to_datetime(history['date']).to_numpy(dtype='datetime64[ns]')
    pred = np.datetime64(prediction_date, 'ns')
    age = ((pred - dates) / np.timedelta64(1, 'D')).astype(np.int64)
    family = config['family']
    if family == 'uniform':
        if config['configuration_id'] == 'uniform_expanding':
            selected = np.ones(len(history), dtype=bool)
        else:
            months = int(config['configuration_id'].split('_')[1])
            cutoff = prediction_date - pd.DateOffset(months=months)
            selected = pd.to_datetime(history.date).ge(cutoff).to_numpy()
        weights = np.zeros(len(history), dtype=np.float64)
        weights[selected] = 1.0
    elif family == 'exponential':
        weights = np.exp(-float(config['parameter_value']) * age)
    elif family == 'linear_finite_horizon':
        weights = np.maximum(0.0, 1.0 - age / float(config['parameter_value']))
    elif family == 'season_geometric':
        target_year = cycle_year(target_cycle)
        years = history.cycle.map(cycle_year).to_numpy(dtype=np.int64)
        k = target_year - years
        if (k < 0).any():
            raise ValueError('Training cycle follows validation prediction cycle')
        weights = np.power(float(config['parameter_value']), k, dtype=np.float64)
    else:
        raise ValueError(f'Unsupported frozen config family {family}')
    if not np.isfinite(weights).all() or (weights < 0).any():
        raise ValueError('Weights must be finite and nonnegative')
    return np.asarray(weights, dtype=np.float64)


def input_fingerprint(history: pd.DataFrame, weights: np.ndarray) -> tuple[str, str]:
    if len(history) != len(weights):
        raise ValueError('History and weights length mismatch')
    payload = b'\n'.join(
        ('\x1f'.join([str(r.match_key), str(r.home), str(r.away), str(int(r.hg)), str(int(r.ag)),
                      pd.Timestamp(r.date).date().isoformat()])).encode()
        for r in history.itertuples(index=False)
    )
    input_fp = sha256_bytes(b'study5-positive-input-v02\n' + payload) if len(history) else ''
    weight_bytes = np.asarray(weights, dtype='<f8').tobytes(order='C')
    weighted_fp = sha256_bytes(b'dixon-coles-penaltyblog-1.13.1-v02\n' + payload + b'\nweights\n' + weight_bytes) if len(history) else ''
    return input_fp, weighted_fp


def fit_spec_fingerprint() -> str:
    import inspect
    from penaltyblog.models.base_model import BaseGoalsModel
    class_path = Path(inspect.getsourcefile(DixonColesGoalModel))
    base_path = Path(inspect.getsourcefile(BaseGoalsModel))
    adapter_path = ROOT / 'scripts/study5_runtime_benchmark_v1_0_0.py'
    spec = {
        'protocol_version': '1.0.0', 'class': 'penaltyblog.models.DixonColesGoalModel',
        'penaltyblog_version': penaltyblog.__version__, 'fit_options': FIT_OPTIONS,
        'use_gradient': True, 'neutral_venue': 'default_all_non_neutral',
        'positive_weight_filter': 'w > 0 before model construction',
        'class_source_sha256': hashlib.sha256(class_path.read_bytes()).hexdigest(),
        'base_source_sha256': hashlib.sha256(base_path.read_bytes()).hexdigest(),
        'adapter_source_sha256': hashlib.sha256(adapter_path.read_bytes()).hexdigest(),
    }
    return sha256_bytes(json.dumps(spec, sort_keys=True, separators=(',', ':')).encode())


def make_plan() -> tuple[list[dict], dict]:
    settings = json.loads(CONFIG_PATH.read_text())
    fixtures = load_fixtures()
    fixtures['date'] = pd.to_datetime(fixtures.date, errors='raise').dt.normalize()
    roles = pd.read_csv(V1_DIR / 'competition_cycle_role_matrix.csv', keep_default_na=False)
    configs = pd.read_csv(V1_DIR / 'experimental_configuration_matrix.csv', keep_default_na=False).to_dict('records')
    validation = roles[roles.proposed_role.eq('initial_validation')]
    desired = {'E0', 'E2', 'USA', 'ESP', 'SWE', 'AUSW'}
    if set(validation.competition_code) & desired != desired:
        raise ValueError('A named benchmark competition has no validation-cycle role')
    preflight = pd.read_csv(ROOT / 'results/tables/study5_research_protocol/v0.2/training_history_fingerprints.csv', keep_default_na=False)
    preflight_map = {(r.gender, r.competition_code, r.prediction_date, r.configuration_id): r
                     for r in preflight.itertuples(index=False)}
    spec_fp = fit_spec_fingerprint()
    jobs = []
    selected_dates = []
    code_to_gender = {r.competition_code: r.gender for r in validation.itertuples(index=False)}
    for code in sorted(desired):
        gender = code_to_gender[code]
        cycle = validation.loc[validation.competition_code.eq(code), 'cycle'].iloc[0]
        comp = validation.loc[validation.competition_code.eq(code), 'competition'].iloc[0]
        comp_data = fixtures[(fixtures.gender.eq(gender)) & fixtures.code.eq(code)].sort_values(['date', 'match_key'], kind='stable')
        cycle_data = comp_data[comp_data.cycle.astype(str).eq(str(cycle))]
        days = pd.DatetimeIndex(cycle_data.date.drop_duplicates().sort_values())
        if len(days) < 3:
            raise ValueError(f'{code} validation cycle has fewer than three distinct fixture dates')
        indexes = [0, len(days) // 2, len(days) - 1]
        date_kind = ['early', 'mid', 'late']
        for label, ix in zip(date_kind, indexes):
            day = pd.Timestamp(days[ix]).normalize()
            if any(x['competition_code'] == code and x['prediction_date'] == day.date().isoformat() for x in selected_dates):
                raise ValueError(f'Duplicate sampled date for {code}')
            selected_dates.append(dict(gender=gender, competition_code=code, competition=comp,
                                       validation_cycle=str(cycle), date_kind=label, prediction_date=day.date().isoformat(),
                                       fixture_count=int(cycle_data.date.eq(day).sum())))
            full_history = comp_data[comp_data.date.lt(day)].sort_values(['date', 'match_key'], kind='stable').copy()
            for config in configs:
                weights_full = config_weight(full_history, config, day, str(cycle))
                positive = weights_full > 0
                supported = full_history.loc[positive].copy().reset_index(drop=True)
                weights = np.asarray(weights_full[positive], dtype=np.float64)
                if not (supported.date < day).all():
                    raise ValueError(f'Same-day/future training history: {code} {day}')
                input_fp, weighted_fp = input_fingerprint(supported, weights)
                row = preflight_map[(gender, code, day.date().isoformat(), config['configuration_id'])]
                if row.weighted_fit_fingerprint != weighted_fp or row.positive_input_fingerprint != input_fp:
                    raise ValueError(f'Benchmark fingerprint differs from preflight: {code} {day} {config["configuration_id"]}')
                cache_key = sha256_bytes(DOMAIN + bytes.fromhex(weighted_fp) + bytes.fromhex(spec_fp)) if weighted_fp else ''
                job_id = f'{gender}|{code}|{day.date().isoformat()}|{config["configuration_id"]}'
                jobs.append(dict(job_id=job_id, gender=gender, competition_code=code, competition=comp,
                    validation_cycle=str(cycle), date_kind=label, prediction_date=day.date().isoformat(),
                    configuration_id=config['configuration_id'], family=config['family'],
                    training_matches_input=int(len(full_history)), positive_weight_matches=int(len(supported)),
                    zero_weight_rows_removed=int(len(full_history)-len(supported)), positive_weight_teams=int(len(set(supported.home)|set(supported.away))),
                    input_fingerprint=input_fp, weighted_fit_fingerprint=weighted_fp, fit_spec_fingerprint=spec_fp,
                    fit_cache_key=cache_key, goals_home=supported.hg.astype(int).tolist(), goals_away=supported.ag.astype(int).tolist(),
                    teams_home=supported.home.astype(str).tolist(), teams_away=supported.away.astype(str).tolist(),
                    weights=weights.tolist()))
    expected = len(desired) * 3 * len(configs)
    if len(jobs) != expected or expected != int(settings['runtime_benchmark']['raw_fit_requests']):
        raise ValueError(f'Benchmark request count mismatch: {len(jobs)} != {expected}')
    return jobs, dict(settings=settings, selected_dates=selected_dates, model_spec_fingerprint=spec_fp,
                      raw_fit_requests=len(jobs), unique_fit_cache_keys=len({j['fit_cache_key'] for j in jobs if j['fit_cache_key']}))


def prepare_positive_support(rows: pd.DataFrame, weights: np.ndarray) -> tuple[pd.DataFrame, np.ndarray]:
    """Filter zero-weight rows before a model can define its team universe."""
    weights = np.asarray(weights, dtype=np.float64)
    if len(rows) != len(weights):
        raise ValueError('Weights and rows differ in length')
    keep = np.isfinite(weights) & (weights > 0)
    return rows.loc[keep].copy(), weights[keep]


def current_peak_rss_mb() -> float:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS returns bytes; Linux returns KiB.
    return float(value / 1_000_000 if sys.platform == 'darwin' else value / 1024)


def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def fit_one(task: dict) -> dict:
    started = time.perf_counter()
    proc = psutil.Process()
    rss_before = proc.memory_info().rss
    result = {k: task[k] for k in ('job_id','gender','competition_code','competition','validation_cycle','date_kind',
              'prediction_date','configuration_id','family','training_matches_input','positive_weight_matches',
              'zero_weight_rows_removed','positive_weight_teams','weighted_fit_fingerprint','fit_spec_fingerprint','fit_cache_key')}
    result.update(fit_status='not_run', error_type='', error_message='', fit_runtime_seconds=0.0,
                  optimizer_iterations='', optimizer_success=False, team_universe_verified=False,
                  worker_pid=os.getpid(), rss_before_mb=round(rss_before/1_000_000, 3),
                  rss_after_mb='', process_peak_rss_mb='')
    try:
        if task['positive_weight_matches'] == 0:
            raise ValueError('No positive-weight training observations')
        with threadpool_limits(limits=1):
            model = DixonColesGoalModel(task['goals_home'], task['goals_away'], task['teams_home'], task['teams_away'],
                                        weights=np.asarray(task['weights'], dtype=np.float64))
            expected_teams = set(task['teams_home']) | set(task['teams_away'])
            if set(map(str, model.teams)) != set(map(str, expected_teams)):
                raise RuntimeError('Model team universe differs from positive-weight support')
            result['team_universe_verified'] = True
            model.fit(minimizer_options=FIT_OPTIONS.copy(), use_gradient=True)
            result['optimizer_iterations'] = int(getattr(model._res, 'nit', 0))
            result['optimizer_success'] = bool(getattr(model._res, 'success', False))
            if not model.fitted or not result['optimizer_success']:
                raise RuntimeError('Fit returned without optimizer success')
            result['fit_status'] = 'success'
    except Exception as exc:
        result['fit_status'] = 'empty_positive_support' if task['positive_weight_matches'] == 0 else 'fit_failed'
        result['error_type'] = type(exc).__name__
        result['error_message'] = str(exc)[:500]
    result['fit_runtime_seconds'] = round(time.perf_counter()-started, 9)
    result['rss_after_mb'] = round(proc.memory_info().rss/1_000_000, 3)
    result['process_peak_rss_mb'] = round(current_peak_rss_mb(), 3)
    return result


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w', encoding='utf-8') as stream:
        json.dump(payload, stream, sort_keys=True, separators=(',', ':'))
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)
    if hasattr(os, 'O_DIRECTORY'):
        dfd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(dfd)
        finally: os.close(dfd)


def rss_sampler(stop: threading.Event, state: dict) -> threading.Thread:
    root_proc = psutil.Process()
    def run():
        while not stop.is_set():
            try:
                procs = [root_proc, *root_proc.children(recursive=True)]
                total = sum(p.memory_info().rss for p in procs if p.is_running())
                state['aggregate_peak_rss_mb'] = max(state.get('aggregate_peak_rss_mb', 0.0), total/1_000_000)
                state['process_count_peak'] = max(state.get('process_count_peak', 0), len(procs))
            except (psutil.Error, OSError):
                pass
            stop.wait(0.025)
    t=threading.Thread(target=run,daemon=True); t.start(); return t


def checkpoint_read(path: Path, taskset_hash: str) -> dict:
    if not path.exists(): return {'taskset_sha256': taskset_hash, 'completed': {}}
    payload=json.loads(path.read_text())
    if payload.get('taskset_sha256') != taskset_hash:
        raise ValueError(f'Checkpoint task set mismatch at {path}')
    return payload


def run_phase(jobs: list[dict], workers: int, checkpoint: Path, taskset_hash: str,
              stop_after_new: int | None = None) -> tuple[dict, float, dict]:
    state=checkpoint_read(checkpoint,taskset_hash)
    completed=state['completed']
    todo=[j for j in jobs if j['job_id'] not in completed]
    sampled={}
    stop=threading.Event(); thread=rss_sampler(stop,sampled)
    start=time.perf_counter(); newly=0
    def save():
        state['completed']=completed; atomic_json(checkpoint,state)
    try:
        if workers==1:
            for task in todo:
                completed[task['job_id']]=fit_one(task); newly+=1; save()
                if stop_after_new is not None and newly>=stop_after_new: break
        else:
            with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
                futures={pool.submit(fit_one,task):task['job_id'] for task in todo}
                for future in concurrent.futures.as_completed(futures):
                    completed[futures[future]]=future.result(); newly+=1; save()
                    if stop_after_new is not None and newly>=stop_after_new:
                        for f in futures: f.cancel()
                        break
    finally:
        stop.set(); thread.join(timeout=2)
    wall=time.perf_counter()-start
    return state,wall,sampled


def summarize_results(rows: list[dict]) -> tuple[pd.DataFrame,pd.DataFrame]:
    detail=pd.DataFrame(rows)
    detail['training_size_bin']=pd.cut(pd.to_numeric(detail.positive_weight_matches),[-1,100,250,500,1000,2000,np.inf],
           labels=['0-100','101-250','251-500','501-1000','1001-2000','2001+']).astype(str)
    grouped=[]
    for keys,g in detail.groupby(['run_workers','configuration_id','training_size_bin'],dropna=False,sort=True):
        times=pd.to_numeric(g.fit_runtime_seconds)
        grouped.append(dict(run_workers=keys[0],configuration_id=keys[1],training_size_bin=keys[2],
            request_rows=len(g),fit_successes=int(g.fit_status.eq('success').sum()),
            technical_failures=int(g.fit_status.eq('fit_failed').sum()),
            empty_positive_support=int(g.fit_status.eq('empty_positive_support').sum()),
            median_fit_seconds=float(times.median()),mean_fit_seconds=float(times.mean()),p90_fit_seconds=float(times.quantile(.9)),
            min_fit_seconds=float(times.min()),max_fit_seconds=float(times.max())))
    return detail,pd.DataFrame(grouped)


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--child-mode',choices=['sequential-start','sequential-resume'])
    parser.add_argument('--scratch-dir',type=Path,default=DEFAULT_SCRATCH)
    args=parser.parse_args()
    if args.child_mode and (args.dry_run or args.run):
        parser.error('--child-mode cannot be combined with --dry-run or --run')
    if not args.child_mode and args.dry_run == args.run:
        parser.error('choose exactly one of --dry-run or --run')
    benchmark_started=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    jobs,plan=make_plan()
    plan_hash=sha256_bytes(json.dumps([{'job_id':j['job_id'],'fit_cache_key':j['fit_cache_key']} for j in jobs],sort_keys=True,separators=(',',':')).encode())
    plan['taskset_sha256']=plan_hash
    if args.dry_run:
        args.scratch_dir.mkdir(parents=True,exist_ok=True)
        atomic_json(args.scratch_dir/'benchmark_plan.json',plan)
        print(json.dumps({k:plan[k] for k in ('raw_fit_requests','unique_fit_cache_keys','taskset_sha256')},sort_keys=True))
        return 0
    if penaltyblog.__version__ != '1.13.1':
        raise RuntimeError(f'Frozen penaltyblog version mismatch: {penaltyblog.__version__}')
    if len(jobs)!=360 or len(plan['selected_dates'])!=18:
        raise RuntimeError('Frozen benchmark design changed')
    args.scratch_dir.mkdir(parents=True,exist_ok=True)
    unique={}
    for job in jobs:
        unique.setdefault(job['fit_cache_key'] if job['fit_cache_key'] else job['job_id'],job)
    unique_jobs=list(unique.values())
    fit_unique_count=sum(j['positive_weight_matches']>0 for j in unique_jobs)
    if args.child_mode:
        seq_cp=args.scratch_dir/'sequential_checkpoint.json'
        if args.child_mode=='sequential-start':
            if seq_cp.exists(): seq_cp.unlink()
            state,wall,rss=run_phase(unique_jobs,1,seq_cp,plan_hash,stop_after_new=max(1,math.ceil(len(unique_jobs)/3)))
            atomic_json(args.scratch_dir/'sequential_first_process.json',dict(wall_seconds=wall,
                persisted_jobs=len(state['completed']),aggregate_peak_rss_mb=rss.get('aggregate_peak_rss_mb',0),
                process_count_peak=rss.get('process_count_peak',1)))
            return 75  # intentional stop after durable checkpoint for recovery validation
        state,wall,rss=run_phase(unique_jobs,1,seq_cp,plan_hash)
        if len(state['completed'])!=len(unique_jobs): raise RuntimeError('Sequential recovery did not complete the task set')
        atomic_json(args.scratch_dir/'sequential_resume_process.json',dict(wall_seconds=wall,
            completed_jobs=len(state['completed']),aggregate_peak_rss_mb=rss.get('aggregate_peak_rss_mb',0),
            process_count_peak=rss.get('process_count_peak',1)))
        return 0
    phase_results=[]; phase_meta=[]
    # Sequential run in two fresh processes: first exits after a durable one-third checkpoint; second resumes.
    seq_cp=args.scratch_dir/'sequential_checkpoint.json'
    if seq_cp.exists(): seq_cp.unlink()
    child_base=[sys.executable,'-m','scripts.study5_runtime_benchmark_v1_0_0','--scratch-dir',str(args.scratch_dir)]
    start_clock=time.perf_counter()
    first_proc=subprocess.run([*child_base,'--child-mode','sequential-start'],cwd=ROOT,text=True,capture_output=True)
    first_process_wall=time.perf_counter()-start_clock
    if first_proc.returncode!=75: raise RuntimeError(f'Controlled interruption did not occur after checkpoint: {first_proc.returncode} {first_proc.stderr[-500:]}')
    first_meta=json.loads((args.scratch_dir/'sequential_first_process.json').read_text())
    persisted_a=int(first_meta['persisted_jobs'])
    resume_clock=time.perf_counter()
    second_proc=subprocess.run([*child_base,'--child-mode','sequential-resume'],cwd=ROOT,text=True,capture_output=True)
    resume_process_wall=time.perf_counter()-resume_clock
    if second_proc.returncode!=0: raise RuntimeError(f'Sequential checkpoint resume failed: {second_proc.returncode} {second_proc.stderr[-1000:]}')
    second_meta=json.loads((args.scratch_dir/'sequential_resume_process.json').read_text())
    second=checkpoint_read(seq_cp,plan_hash)
    if len(second['completed'])!=len(unique_jobs) or len(second['completed'])<persisted_a:
        raise RuntimeError('Checkpoint resume did not recover every sequential job')
    seq_records=list(second['completed'].values())
    for r in seq_records: r['run_workers']=1; r['run_mode']='sequential_interrupted_then_resumed'
    phase_results.extend(seq_records)
    phase_meta.append(dict(workers=1,wall_seconds=first_process_wall+resume_process_wall,fit_seconds_sum=sum(float(x['fit_runtime_seconds']) for x in seq_records),
       aggregate_peak_rss_mb=max(first_meta.get('aggregate_peak_rss_mb',0),second_meta.get('aggregate_peak_rss_mb',0)),
       checkpoint_initial_jobs=persisted_a,checkpoint_resumed_jobs=len(unique_jobs)-persisted_a,recovered_without_refit=persisted_a,
       recovery_verified=True,unique_model_fit_jobs=fit_unique_count,unique_tasks_including_empty_support=len(unique_jobs)))
    # Parallel cold runs with isolated atomic checkpoints, for the same unique job set.
    for workers in (2,4):
        cp=args.scratch_dir/f'parallel_{workers}_checkpoint.json'
        if cp.exists(): cp.unlink()
        state,wall,rss=run_phase(unique_jobs,workers,cp,plan_hash)
        if len(state['completed'])!=len(unique_jobs): raise RuntimeError(f'Parallel checkpoint incomplete: {workers}')
        records=list(state['completed'].values())
        for r in records: r['run_workers']=workers; r['run_mode']=f'parallel_{workers}'
        phase_results.extend(records)
        phase_meta.append(dict(workers=workers,wall_seconds=wall,fit_seconds_sum=sum(float(x['fit_runtime_seconds']) for x in records),
           aggregate_peak_rss_mb=rss.get('aggregate_peak_rss_mb',0),checkpoint_initial_jobs=0,checkpoint_resumed_jobs=0,
           recovered_without_refit=0,recovery_verified=True,unique_model_fit_jobs=fit_unique_count,
           unique_tasks_including_empty_support=len(unique_jobs)))
    # Expand reused logical requests for every worker mode; configuration rows remain explicit.
    results_by_mode={}
    for r in phase_results:
        identity=r['fit_cache_key'] if r['fit_cache_key'] else r['job_id']
        results_by_mode.setdefault(r['run_workers'],{})[identity]=r
    logical=[]
    for job in jobs:
        cache_identity=job['fit_cache_key'] if job['fit_cache_key'] else job['job_id']
        for workers in (1,2,4):
            unique_result=results_by_mode[workers][cache_identity]
            row={k:v for k,v in unique_result.items() if k not in ('goals_home','goals_away','teams_home','teams_away','weights')}
            row.update(configuration_id=job['configuration_id'],logical_job_id=job['job_id'],
                       fit_representative_configuration_id=unique_result['configuration_id'],
                       cache_reused=(job['job_id']!=unique_result['job_id']),cache_representative_job_id=unique_result['job_id'])
            logical.append(row)
    logical_detail,by_group=summarize_results(logical)
    unique_detail=pd.DataFrame(phase_results)
    unique_detail['training_size_bin']=pd.cut(pd.to_numeric(unique_detail.positive_weight_matches),[-1,100,250,500,1000,2000,np.inf],
           labels=['0-100','101-250','251-500','501-1000','1001-2000','2001+']).astype(str)
    by_group.to_csv(args.scratch_dir/'fit_runtime_by_configuration_size.csv',index=False)
    unique_detail.to_csv(args.scratch_dir/'unique_fit_runtime_detail.csv',index=False)
    pd.DataFrame(logical).to_csv(args.scratch_dir/'logical_request_cache_map.csv',index=False)
    pd.DataFrame(plan['selected_dates']).to_csv(args.scratch_dir/'selected_validation_dates.csv',index=False)
    pd.DataFrame(phase_meta).to_csv(args.scratch_dir/'execution_modes.csv',index=False)
    stats=pd.DataFrame(phase_results)
    success=int(stats[stats.run_workers.eq(1)].fit_status.eq('success').sum())
    total_fail=int(stats[stats.run_workers.eq(1)].fit_status.eq('fit_failed').sum())
    empty_support=int(stats[stats.run_workers.eq(1)].fit_status.eq('empty_positive_support').sum())
    natural_hits=sum(bool(j['fit_cache_key']) for j in jobs)-len({j['fit_cache_key'] for j in jobs if j['fit_cache_key']})
    probe_key=next((j['fit_cache_key'] for j in jobs if j['fit_cache_key']), '')
    measured_cache={r['fit_cache_key']:r for r in phase_results if r['run_workers']==1 and r['fit_cache_key']}
    cache_probe_result=measured_cache.get(probe_key)
    cache_probe_hit=bool(probe_key and cache_probe_result is not None)
    if not cache_probe_hit: raise RuntimeError('Exact fingerprint cache replay probe failed')
    # Production work estimate uses each unique preflight fingerprint once, by representative config/size bin.
    fpd=pd.read_csv(ROOT/'results/tables/study5_research_protocol/v0.2/training_history_fingerprints.csv',keep_default_na=False)
    fpd=fpd[fpd.weighted_fit_fingerprint.ne('')].drop_duplicates('weighted_fit_fingerprint',keep='first').copy()
    fpd['training_size_bin']=pd.cut(pd.to_numeric(fpd.positive_weight_matches),[-1,100,250,500,1000,2000,np.inf],
         labels=['0-100','101-250','251-500','501-1000','1001-2000','2001+']).astype(str)
    logical_stats=pd.DataFrame(logical)
    logical_stats=logical_stats[logical_stats.run_workers.eq(1)]
    logical_stats['training_size_bin']=pd.cut(pd.to_numeric(logical_stats.positive_weight_matches),[-1,100,250,500,1000,2000,np.inf],
         labels=['0-100','101-250','251-500','501-1000','1001-2000','2001+']).astype(str)
    bench_med=logical_stats.groupby(['configuration_id','training_size_bin']).fit_runtime_seconds.median()
    fallback=logical_stats.groupby('configuration_id').fit_runtime_seconds.median()
    est_rows=[]; estimated=0.0
    for (cid,bn),g in fpd.groupby(['configuration_id','training_size_bin'],sort=True):
        count=len(g); med=float(bench_med.get((cid,bn),fallback[cid])); estimated+=count*med
        est_rows.append(dict(configuration_id=cid,training_size_bin=bn,unique_production_fingerprints=count,
                             benchmark_median_fit_seconds=med,estimated_sequential_fit_seconds=count*med,
                             timing_source='same config/size bin' if (cid,bn) in bench_med.index else 'configuration median fallback'))
    pd.DataFrame(est_rows).to_csv(args.scratch_dir/'production_runtime_estimate_by_config_size.csv',index=False)
    mode=pd.DataFrame(phase_meta).set_index('workers')
    speedup4=float(mode.loc[1,'wall_seconds']/mode.loc[4,'wall_seconds']) if mode.loc[4,'wall_seconds'] else float('nan')
    estimate=dict(unique_production_fit_fingerprints=len(fpd),estimated_sequential_fit_hours=estimated/3600,
                  measured_4_worker_speedup=speedup4,estimated_4_worker_wall_hours=estimated/max(speedup4,1e-9)/3600,
                  estimated_scope='Dixon-Coles fitting only; excludes forecast generation, serialization, inference and process startup outside benchmark phases')
    benchmark_finished=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    report=dict(protocol_version='1.0.0',benchmark_status='completed',accuracy_or_predictive_metrics_calculated=False,
        benchmark_started_utc=benchmark_started,benchmark_finished_utc=benchmark_finished,
        validation_only=True,logical_fit_requests=len(jobs),unique_fingerprints=plan['unique_fit_cache_keys'],
        unique_tasks_including_empty_support=len(unique_jobs),empty_support_requests=empty_support,natural_cache_reuse_requests=natural_hits,
        cache_replay_probe_hits=int(cache_probe_hit),cache_replay_probe_performed_without_model_fit=True,
        fit_successes_sequential=success,technical_failures_sequential=total_fail,
        checkpoint_resume=dict(interrupted_after=persisted_a,recovered_without_refit=persisted_a,remaining_jobs_resumed=len(unique_jobs)-persisted_a),
        execution_modes=phase_meta,production_runtime_estimate=estimate,selected_dates=plan['selected_dates'],
        fit_spec_fingerprint=plan['model_spec_fingerprint'],fit_options=FIT_OPTIONS,
        note='No prediction method was called. Fit likelihoods, model parameters and predictive accuracy are not emitted.')
    atomic_json(args.scratch_dir/'benchmark_report.json',report)
    OUT_DIR.mkdir(parents=True,exist_ok=True)
    for name in ('fit_runtime_by_configuration_size.csv','unique_fit_runtime_detail.csv','logical_request_cache_map.csv',
                 'selected_validation_dates.csv','execution_modes.csv','production_runtime_estimate_by_config_size.csv','benchmark_report.json'):
        shutil.copy2(args.scratch_dir/name,OUT_DIR/name)
    from penaltyblog.models.base_model import BaseGoalsModel
    import inspect
    package_sources={}
    for label,obj in [('dixon_coles.py',DixonColesGoalModel),('base_model.py',BaseGoalsModel)]:
        source=Path(inspect.getsourcefile(obj))
        package_sources[label]={'path':str(source),'sha256':sha256_file(source)}
    protocol_manifest=V1_DIR/'reproducibility_manifest.json'
    if not protocol_manifest.is_file(): raise RuntimeError('Frozen protocol manifest is missing')
    input_paths=[
      ROOT/'data/processed/matches_extended.csv',ROOT/'data/processed/international_matches_candidates.csv',
      ROOT/'results/tables/study3_protocol/frozen_competition_sample.csv',ROOT/'data/processed/womens_matches_candidates.csv',
      ROOT/'results/tables/study5_research_protocol/v1.0.0/competition_cycle_role_matrix.csv',
      ROOT/'results/tables/study5_research_protocol/v1.0.0/experimental_configuration_matrix.csv',
      ROOT/'results/tables/study5_research_protocol/v0.2/training_history_fingerprints.csv',protocol_manifest]
    output_names=['fit_runtime_by_configuration_size.csv','unique_fit_runtime_detail.csv','logical_request_cache_map.csv',
                  'selected_validation_dates.csv','execution_modes.csv','production_runtime_estimate_by_config_size.csv','benchmark_report.json']
    benchmark_manifest={
      'protocol_version':'1.0.0','benchmark_kind':'technical runtime only; validation dates only',
      'started_utc':benchmark_started,'finished_utc':benchmark_finished,'protocol_manifest_sha256':sha256_file(protocol_manifest),
      'benchmark_source_code':{'path':'scripts/study5_runtime_benchmark_v1_0_0.py','sha256':sha256_file(Path(__file__))},
      'loader_source_code':{'path':'scripts/study5_short_window_audit.py','sha256':sha256_file(ROOT/'scripts/study5_short_window_audit.py')},
      'installed_model_sources':package_sources,
      'input_files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256_file(p),'bytes':p.stat().st_size} for p in input_paths],
      'output_files':[{'path':(OUT_DIR/n).relative_to(ROOT).as_posix(),'sha256':sha256_file(OUT_DIR/n),'bytes':(OUT_DIR/n).stat().st_size} for n in output_names],
      'versions':{'python':sys.version,'platform':platform.platform(),
         **{k:importlib.metadata.version(k) for k in ('penaltyblog','numpy','pandas','scipy','psutil','threadpoolctl')}},
      'benchmark_design':{'validation_only':True,'competitions':plan['selected_dates'],'logical_fit_requests':len(jobs),
         'unique_fit_cache_keys':plan['unique_fit_cache_keys'],'unique_tasks_including_empty_support':len(unique_jobs),
         'worker_counts':[1,2,4],'date_selection':'earliest, middle-index and latest distinct validation fixture date',
         'configuration_count':20,'accuracy_calculated':False,'prediction_methods_called':False},
      'scratch_execution':{'path':str(args.scratch_dir),'outside_iCloud_workspace':True,
         'checkpoint_files':['sequential_checkpoint.json','parallel_2_checkpoint.json','parallel_4_checkpoint.json'],
         'atomic_checkpointing':'flush + fsync temporary JSON, atomic os.replace, fsync parent directory',
         'interrupted_recovery':'sequential worker process intentionally exits with code 75 after first third is atomically checkpointed; a fresh process resumes the remaining jobs'},
      'rng':'none; date anchors and fit task order are deterministic'},
    atomic_json(OUT_DIR/'benchmark_manifest.json',benchmark_manifest)
    print(json.dumps(dict(status='completed',logical_fit_requests=len(jobs),unique_fingerprints=plan['unique_fit_cache_keys'],
                          sequential_success=success,sequential_technical_failures=total_fail,
                          worker_4_speedup=round(speedup4,3),checkpoint_recovery=True),sort_keys=True))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
