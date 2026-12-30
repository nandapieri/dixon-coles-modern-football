#!/usr/bin/env python3
"""Task 35B read-only fingerprint/workload preflight; never fits or predicts."""
from __future__ import annotations

import hashlib, json, math, shutil, time
from pathlib import Path
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_flagged_cycle_exclusion_preflight/v1.0.0'
DOC=ROOT/'docs/study5_flagged_cycle_exclusion_preflight_v1.0.0.md'
T31=ROOT/'results/tables/study5_historical_window_evaluation/v1.0.0'
T32=ROOT/'results/tables/study5_temporal_weighting_evaluation/v1.0.0'
T33=ROOT/'results/tables/study5_cross_season_stability/v1.0.0'
T34=ROOT/'results/tables/study5_explanatory_analysis/v1.0.0'
T35=ROOT/'results/tables/study5_statistical_inference/v1.0.0'
PROTOCOL=ROOT/'results/tables/study5_research_protocol/v1.0.0'
BENCH=PROTOCOL/'runtime_benchmark'

from scripts import study5_historical_window_evaluation_v1_0_0 as base
from scripts.study5_short_window_audit import load_fixtures
from scripts.study5_temporal_weighting_evaluation_v1_0_0 import weight_vector, DOMAIN, ALL20


def sha(path:Path)->str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def verify_artifact_manifest(path:Path)->dict:
    m=json.loads(path.read_text());bad=[]
    for row in m.get('artifacts',[]):
        p=ROOT/row['path']
        if not p.is_file() or sha(p)!=row['sha256']:bad.append(row['path'])
    for row in m.get('source_manifests',[]):
        p=ROOT/row['path']
        if not p.is_file() or sha(p)!=row['sha256']:bad.append(row['path'])
    if bad:raise RuntimeError(f'Artifact manifest mismatch {path}: {bad[:8]}')
    return {'path':str(path.relative_to(ROOT)),'sha256':sha(path),'artifact_count':len(m.get('artifacts',[])),'status':'PASS'}


def preflight()->dict:
    manifests={}
    for n,p in [('task31',T31),('task32',T32),('task33',T33),('task34',T34),('task35',T35)]:
        manifests[n]=verify_artifact_manifest(p/'artifact_integrity_manifest.json')
    scientific=base.verify_scientific_manifest()
    roles=pd.read_csv(PROTOCOL/'competition_cycle_role_matrix.csv',keep_default_na=False)
    flagged=roles[roles.proposed_role.eq('flagged_training_history_only')]
    if len(flagged)!=1:raise RuntimeError(f'Expected the frozen single flagged cycle, found {len(flagged)}')
    f=flagged.iloc[0]
    if not (f.gender=='women' and f.competition_code=='WSL' and f.cycle=='2020/21'):
        raise RuntimeError(f'Unexpected frozen flagged cycle: {f.to_dict()}')
    reason=str(f.completeness_evidence)
    if 'awarded' not in reason or 'no played regulation score' not in reason:raise RuntimeError('Frozen flagged-cycle reason mismatch')
    plan=(ROOT/'docs/study5_research_protocol_v1.0.0.md').read_text()
    sap=(ROOT/'docs/study5_statistical_analysis_plan_v1.0.0.md').read_text()
    if 'exclude all rows from flagged cycles' not in plan or 'flagged-cycle-exclusion history sensitivity' not in sap:
        raise RuntimeError('Frozen flagged-cycle exclusion rule not found')
    if 'genuinely_incomplete_scored_cycle' not in reason:raise RuntimeError('Cycle must remain distinct from unverified cycles')
    pre35=pd.read_csv(T35/'registered_sensitivity_feasibility.csv')
    p=pre35[pre35.sensitivity.eq('flagged_cycle_exclusion')]
    if p.empty or not p.status.astype(str).str.contains('pending').any():raise RuntimeError('Task35 pending-sensitivity record not found')
    return {'status':'PASS','scientific_manifest':scientific,'artifact_manifests':manifests,
        'frozen_flagged_cycle':{'gender':f.gender,'competition_code':f.competition_code,'competition':f.competition,'cycle':f.cycle,
            'cycle_status':f.cycle_status,'role':f.proposed_role,'candidate_scored_rows':int(f.candidate_result_fixtures),
            'first_date':f.first_fixture_date,'last_date':f.last_fixture_date,'reason':reason},
        'task35_sensitivity_pending_record_verified':True}


def get_selection_sets()->dict[str,list[str]]:
    m=pd.read_csv(T32/'fixed_selection_manifest.csv',keep_default_na=False)
    w=m[(m.gender.eq('women'))&(m.competition_code.eq('WSL'))]
    out={}
    for r in w.itertuples(index=False):out[str(r.selection_strategy)]=[x for x in str(r.candidate_configurations).split(';') if x]
    h1=['uniform_3_months','uniform_6_months','uniform_12_months','uniform_18_months','uniform_24_months','uniform_36_months','uniform_expanding']
    out['best_uniform_window']=h1
    return out


def main()->None:
    started=time.perf_counter();OUT.mkdir(parents=True,exist_ok=True)
    pf=preflight();flag=pf['frozen_flagged_cycle'];code=flag['competition_code'];gender=flag['gender'];cycle=flag['cycle']
    roles=pd.read_csv(PROTOCOL/'competition_cycle_role_matrix.csv',keep_default_na=False)
    roles['cycle']=roles.cycle.map(base.canonical_cycle)
    wroles=roles[(roles.gender.eq(gender))&(roles.competition_code.eq(code))]
    target_roles=wroles[wroles.proposed_role.isin(['initial_validation','out_of_sample'])].copy()
    fixtures=load_fixtures();fixtures['date']=pd.to_datetime(fixtures.date,errors='raise').dt.normalize();fixtures['cycle']=fixtures.cycle.map(base.canonical_cycle)
    comp=fixtures[(fixtures.gender.eq(gender))&(fixtures.code.eq(code))].sort_values(['date','match_key'],kind='stable').reset_index(drop=True)
    flagged_rows=comp[comp.cycle.eq(cycle)].copy()
    if len(flagged_rows)!=flag['candidate_scored_rows']:raise RuntimeError(f'Flagged row-count mismatch: {len(flagged_rows)} != {flag["candidate_scored_rows"]}')
    target=comp.merge(target_roles[['cycle','proposed_role','candidate_result_fixtures']],on='cycle',how='inner',validate='many_to_one')
    if target.empty:raise RuntimeError('No frozen validation/OOS WSL target fixtures found')
    old=pd.concat([pd.read_parquet(T32/'validation_predictions.parquet'),pd.read_parquet(T32/'oos_predictions.parquet')],ignore_index=True)
    old=old[(old.gender.eq(gender))&(old.competition_code.eq(code))].copy()
    old['prediction_date']=pd.to_datetime(old.prediction_date,errors='raise').dt.normalize()
    if set(old.configuration_id.unique())!=set(ALL20):raise RuntimeError('Task32 WSL predictions do not contain all 20 configurations')
    if old.duplicated(['cycle','prediction_date','configuration_id','fixture_key']).any():raise RuntimeError('Duplicate WSL stored prediction rows')
    model_fp=base.model_spec_fingerprint()
    frozen_model=json.loads((T32/'execution_preflight_manifest.json').read_text())['model_spec_fingerprint']
    if model_fp!=frozen_model:raise RuntimeError('Frozen model spec fingerprint differs from current verified environment')

    day_cfg=old.groupby(['cycle','prediction_date','configuration_id'],as_index=False,sort=True).agg(
        stored_rows=('fixture_key','size'),stored_positive_input_fingerprint=('positive_input_fingerprint','first'),
        stored_weighted_fit_fingerprint=('weighted_fit_fingerprint','first'),stored_fit_cache_key=('fit_cache_key','first'),
        stored_statuses=('status',lambda s:';'.join(sorted(set(map(str,s))))))
    # Each stored date/config group has one fingerprint and fit-cache identity across its fixtures.
    varied=old.groupby(['cycle','prediction_date','configuration_id']).agg(
        input_fp_n=('positive_input_fingerprint','nunique'),weighted_fp_n=('weighted_fit_fingerprint','nunique'),cache_key_n=('fit_cache_key','nunique'))
    if varied[['input_fp_n','weighted_fp_n','cache_key_n']].gt(1).any().any():raise RuntimeError('Stored per-date/config fingerprint is not constant across fixture rows')

    old_keys={str(x) for x in old.fit_cache_key.dropna().astype(str) if str(x)}
    date_fixture_key={}
    for (d,k),g in old.groupby(['prediction_date','fixture_key'],sort=False):
        date_fixture_key[(pd.Timestamp(d),str(k))]={str(x) for x in g.fit_cache_key.dropna().astype(str) if str(x)}
    by_cycle={str(c):str(r.proposed_role) for c,r in target_roles.set_index('cycle').iterrows()}
    target_dates=target.groupby(['cycle','date'],sort=True).agg(target_fixture_rows=('match_key','size')).reset_index()
    target_dates=target_dates.rename(columns={'date':'prediction_date'})
    jobrows=[]
    for r in day_cfg.itertuples(index=False):
        day=pd.Timestamp(r.prediction_date).normalize();cyc=str(r.cycle);cid=str(r.configuration_id)
        hist=comp[comp.date.lt(day)].copy().reset_index(drop=True)
        if hist.cycle.nunique()==0:raise RuntimeError(f'No input history for {day} {cid}')
        weights=(base.weights_for(hist,cid,day) if cid.startswith('uniform_')
                 else weight_vector(hist,cid,day,cyc));keep=np.isfinite(weights)&(weights>0)
        ip0,fp0=base.fingerprint(hist.loc[keep].reset_index(drop=True),np.asarray(weights[keep],dtype=np.float64))
        if ip0!=str(r.stored_positive_input_fingerprint) or fp0!=str(r.stored_weighted_fit_fingerprint):
            raise RuntimeError(f'Baseline fingerprint probe failed for {day.date()} {cid}')
        hnew=hist[hist.cycle.ne(cycle)].reset_index(drop=True)
        wnew=(base.weights_for(hnew,cid,day) if cid.startswith('uniform_')
              else weight_vector(hnew,cid,day,cyc));knew=np.isfinite(wnew)&(wnew>0)
        ip1,fp1=base.fingerprint(hnew.loc[knew].reset_index(drop=True),np.asarray(wnew[knew],dtype=np.float64))
        key1=base.sha_bytes(DOMAIN+bytes.fromhex(fp1)+bytes.fromhex(model_fp)) if fp1 else ''
        oldkey=str(r.stored_fit_cache_key) if pd.notna(r.stored_fit_cache_key) else ''
        same=fp0==fp1
        direct_rows=0
        if not same and key1:
            z=old[(old.cycle.astype(str).eq(cyc))&(old.prediction_date.eq(day))&(old.configuration_id.eq(cid))]
            direct_rows=sum(key1 in date_fixture_key.get((day,str(x.fixture_key)),set()) for x in z.itertuples(index=False))
        oldtargetteams=set(hist.loc[keep,'home'].astype(str))|set(hist.loc[keep,'away'].astype(str))
        newteams=set(hnew.loc[knew,'home'].astype(str))|set(hnew.loc[knew,'away'].astype(str))
        trows=target[(target.cycle.astype(str).eq(cyc))&(target.date.eq(day))]
        oldcold=sum(int(str(x.home) not in oldtargetteams)+int(str(x.away) not in oldtargetteams) for x in trows.itertuples(index=False))
        newcold=sum(int(str(x.home) not in newteams)+int(str(x.away) not in newteams) for x in trows.itertuples(index=False))
        jobrows.append({'gender':gender,'competition_code':code,'cycle':cyc,'stage':by_cycle[cyc],'prediction_date':day.date().isoformat(),
            'configuration_id':cid,'fixture_rows':int(r.stored_rows),'training_rows_before_positive':int(keep.sum()),
            'training_rows_after_positive':int(knew.sum()),'flagged_rows_in_history':int(hist.cycle.eq(cycle).sum()),
            'flagged_positive_rows_before_exclusion':int((hist.cycle.eq(cycle).to_numpy()&keep).sum()),
            'positive_input_fingerprint_before':ip0,'positive_input_fingerprint_after':ip1,
            'weighted_fit_fingerprint_before':fp0,'weighted_fit_fingerprint_after':fp1,'fit_cache_key_before':oldkey,'fit_cache_key_after':key1,
            'training_input_changed':not same,'existing_exact_fit_key_anywhere':bool(key1 and key1 in old_keys),
            'same_date_fixture_forecast_rows_reusable':int(direct_rows),
            'forecast_rows_needing_new_prediction':0 if same else int(r.stored_rows-direct_rows),
            'positive_training_teams_before':len(oldtargetteams),'positive_training_teams_after':len(newteams),
            'positive_training_teams_removed':len(oldtargetteams-newteams),'cold_start_team_slots_before':oldcold,'cold_start_team_slots_after':newcold,
            'additional_cold_start_slots':max(newcold-oldcold,0)})
    jobs=pd.DataFrame(jobrows)
    if not jobs.training_input_changed.any():raise RuntimeError('Expected flagged cycle to alter at least one positive input')
    jobs.to_csv(OUT/'wsl_date_configuration_fingerprint_changes.csv',index=False,lineterminator='\n')
    changed=jobs[jobs.training_input_changed].copy()
    rolesummary=jobs.groupby(['cycle','stage'],as_index=False).agg(prediction_dates=('prediction_date','nunique'),
        date_configuration_jobs=('configuration_id','size'),configs=('configuration_id','nunique'),stored_forecast_rows=('fixture_rows','sum'),
        changed_date_configuration_jobs=('training_input_changed','sum'),changed_forecast_rows=('fixture_rows',lambda s:int(s[jobs.loc[s.index,'training_input_changed']].sum())),
        changed_positive_input_rows=('flagged_positive_rows_before_exclusion','sum'))
    rolesummary.to_csv(OUT/'wsl_cycle_stage_workload.csv',index=False,lineterminator='\n')
    cfgsummary=jobs.groupby('configuration_id',as_index=False).agg(target_date_config_jobs=('prediction_date','size'),changed_date_config_jobs=('training_input_changed','sum'),
        total_stored_forecast_rows=('fixture_rows','sum'),changed_forecast_rows=('fixture_rows',lambda s:int(s[jobs.loc[s.index,'training_input_changed']].sum())),
        min_affected_date=('prediction_date',lambda s: min(s[jobs.loc[s.index,'training_input_changed']]) if jobs.loc[s.index,'training_input_changed'].any() else ''),
        max_affected_date=('prediction_date',lambda s: max(s[jobs.loc[s.index,'training_input_changed']]) if jobs.loc[s.index,'training_input_changed'].any() else ''),
        changed_unique_fit_keys=('fit_cache_key_after',lambda s:s[jobs.loc[s.index,'training_input_changed']].nunique()))
    cfgsummary.to_csv(OUT/'wsl_configuration_workload.csv',index=False,lineterminator='\n')

    sets=get_selection_sets();selection_rows=[]
    valid_cycles=set(target_roles.cycle.astype(str))
    for strategy,candidates in sorted(sets.items()):
        eligible_cycles=sorted(valid_cycles,key=base.cycle_year)
        # Initial fixed selectors use only initial validation; rolling selectors use a completed cycle immediately preceding each OOS fold.
        fixed_cycles=[str(r.cycle) for r in target_roles.itertuples(index=False) if r.proposed_role=='initial_validation']
        rolling_cycles=[]
        oos=target_roles[target_roles.proposed_role.eq('out_of_sample')].sort_values('complete_cycle_rank')
        rank_by_cycle=dict(zip(target_roles.cycle.astype(str),target_roles.complete_cycle_rank))
        for r in oos.itertuples(index=False):
            prev=[c for c in valid_cycles if rank_by_cycle.get(c,999)==int(r.complete_cycle_rank)-1]
            rolling_cycles.extend(prev)
        selection_cycles=sorted(set(fixed_cycles+rolling_cycles),key=base.cycle_year)
        sub=changed[changed.configuration_id.isin(candidates)&changed.cycle.astype(str).isin(selection_cycles)]
        selection_rows.append({'selection_strategy':strategy,'candidate_configuration_count':len(candidates),
            'initial_fixed_selection_cycle':';'.join(fixed_cycles),'rolling_preceding_cycles':';'.join(sorted(set(rolling_cycles),key=base.cycle_year)),
            'unique_selection_cycles_affected':sub.cycle.nunique(),'changed_candidate_date_configuration_jobs':len(sub),
            'changed_candidate_configurations':sub.configuration_id.nunique(),
            'candidate_forecast_rows_to_refresh':int(sub.fixture_rows.sum()),
            'candidate_forecast_rows_directly_reusable':int(sub.same_date_fixture_forecast_rows_reusable.sum()),
            'candidate_forecast_rows_requiring_new_predictions':int(sub.forecast_rows_needing_new_prediction.sum()),
            'selection_thresholds_to_recompute':'40-fixture primary and 100-fixture sensitivity; same 80% fraction; no fallback'})
    sel=pd.DataFrame(selection_rows);sel.to_csv(OUT/'selection_recomputation_workload.csv',index=False,lineterminator='\n')

    changed_keys=changed[changed.fit_cache_key_after.astype(str).ne('')].copy()
    unique_changed=changed_keys.drop_duplicates('fit_cache_key_after')
    required_jobs=changed_keys[changed_keys.forecast_rows_needing_new_prediction.gt(0)].drop_duplicates('fit_cache_key_after')
    existing_key=unique_changed.fit_cache_key_after.isin(old_keys)
    same_date_key=unique_changed.same_date_fixture_forecast_rows_reusable.gt(0)
    # The repository archives forecast rows/fingerprints, not fitted model objects. A same-date+fixture exact-key match reuses the saved forecast.
    # An elsewhere-only key is mathematical equivalence, but not a recoverable model object in this repo; count it in the conservative run plan.
    benchmark=pd.read_csv(BENCH/'production_runtime_estimate_by_config_size.csv')
    modes=pd.read_csv(BENCH/'execution_modes.csv')
    one=float(modes.loc[modes.workers.eq(1),'wall_seconds'].iloc[0]);two=float(modes.loc[modes.workers.eq(2),'wall_seconds'].iloc[0]);speedup=one/two
    sizes=[]
    for r in required_jobs.itertuples(index=False):
        n=int(jobs.loc[(jobs.fit_cache_key_after==r.fit_cache_key_after)&jobs.training_input_changed,'training_rows_after_positive'].iloc[0])
        b='0-100' if n<=100 else '101-250' if n<=250 else '251-500' if n<=500 else '501-1000' if n<=1000 else '1001-2000' if n<=2000 else '2001+'
        cid=str(jobs.loc[(jobs.fit_cache_key_after==r.fit_cache_key_after)&jobs.training_input_changed,'configuration_id'].iloc[0])
        q=benchmark[(benchmark.configuration_id.eq(cid))&(benchmark.training_size_bin.eq(b))]
        if q.empty:q=benchmark[benchmark.configuration_id.eq(cid)]
        if q.empty:raise RuntimeError(f'No frozen benchmark timing for {cid}/{b}')
        sizes.append({'fit_cache_key_after':r.fit_cache_key_after,'configuration_id':cid,'positive_training_matches':n,'training_size_bin':b,
            'benchmark_median_fit_seconds':float(q.benchmark_median_fit_seconds.iloc[0]),'estimated_sequential_fit_seconds':float(q.benchmark_median_fit_seconds.iloc[0])})
    timed=pd.DataFrame(sizes)
    timed.to_csv(OUT/'new_fit_runtime_estimate.csv',index=False,lineterminator='\n')
    runtime_sum=float(timed.estimated_sequential_fit_seconds.sum()) if len(timed) else 0.0
    workload={'flagged_scored_rows':len(flagged_rows),'candidate_evaluation_fixtures_retained':int(target_roles.candidate_result_fixtures.sum()),
        'wsl_validation_fixtures':int(target_roles.loc[target_roles.proposed_role.eq('initial_validation'),'candidate_result_fixtures'].sum()),
        'wsl_oos_fixtures':int(target_roles.loc[target_roles.proposed_role.eq('out_of_sample'),'candidate_result_fixtures'].sum()),
        'target_dates':int(jobs.prediction_date.nunique()),'date_configuration_jobs':len(jobs),'changed_date_configuration_jobs':int(jobs.training_input_changed.sum()),
        'changed_fingerprint_jobs':int(len(changed_keys)),'unique_changed_fit_cache_keys':int(len(unique_changed)),
        'unique_changed_keys_matching_any_archived_fit_key':int(existing_key.sum()),
        'unique_changed_keys_with_same_date_fixture_forecasts':int(same_date_key.sum()),
        'unique_fit_keys_requiring_fit_if_only_repo_artifacts_are_available':int(required_jobs.fit_cache_key_after.nunique()),
        'forecast_rows_to_refresh_before_exact_forecast_reuse':int(changed.fixture_rows.sum()),
        'forecast_rows_directly_reusable_from_exact_same_date_fixture_key':int(changed.same_date_fixture_forecast_rows_reusable.sum()),
        'forecast_rows_requiring_new_prediction':int(changed.forecast_rows_needing_new_prediction.sum()),
        'max_additional_cold_start_team_slots':int(changed.additional_cold_start_slots.max()),
        'changed_input_jobs_with_any_cold_start_increase':int(changed.additional_cold_start_slots.gt(0).sum()),
        'estimated_sequential_fit_seconds_from_benchmark_medians':runtime_sum,
        'benchmark_1worker_to_2worker_wall_speedup_observed':speedup,
        'estimated_two_worker_fit_seconds_ideal_parallel':runtime_sum/2,
        'estimated_two_worker_fit_minutes_ideal_parallel':runtime_sum/2/60,
        'runtime_scope':'benchmark-median fit time divided by two workers; fit stage only, excludes prediction, selection, checkpoint serialization, bootstrap inference and startup; benchmark is a small sample',
        'fitting_started':False,'protocol_changed':False,'new_data_acquired':False,'evaluation_fixture_set_changed':False}
    (OUT/'workload_summary.json').write_text(json.dumps(workload,indent=2,sort_keys=True)+'\n')
    report=write_report(pf,flagged_rows,target_roles,jobs,rolesummary,cfgsummary,sel,workload,speedup)
    elapsed=time.perf_counter()-started
    report.update({'preflight_runtime_seconds':elapsed,'status':'complete','model_fits':0,'prediction_calls':0,'new_datasets':0})
    (OUT/'execution_preflight.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    manifest_files=[DOC,*[p for p in OUT.iterdir() if p.is_file() and p.name!='artifact_integrity_manifest.json'],Path(__file__).resolve()]
    man={'task':'Task 35B flagged-cycle exclusion sensitivity preflight','protocol_version':'1.0.0','artifacts':[
        {'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(manifest_files)],
        'artifact_count':len(manifest_files),'source_code':{'path':str(Path(__file__).relative_to(ROOT)),'sha256':sha(Path(__file__))},
        'generated_utc':pd.Timestamp.now(tz='UTC').isoformat(),'fitting_started':False}
    (OUT/'artifact_integrity_manifest.json').write_text(json.dumps(man,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':'complete','flagged_cycle':cycle,'changed_date_config_jobs':workload['changed_date_configuration_jobs'],
        'unique_fit_keys_requiring_fit':workload['unique_fit_keys_requiring_fit_if_only_repo_artifacts_are_available'],
        'new_prediction_rows':workload['forecast_rows_requiring_new_prediction'],'two_worker_fit_minutes_ideal':workload['estimated_two_worker_fit_minutes_ideal_parallel'],
        'artifacts':len(manifest_files)},indent=2))


def write_report(pf,flagged_rows,target_roles,jobs,rolesummary,cfgsummary,sel,workload,speedup)->dict:
    flag=pf['frozen_flagged_cycle']
    changed=jobs[jobs.training_input_changed]
    affected_cfg=changed.groupby('configuration_id').size().sort_values(ascending=False)
    role_lines='\n'.join(f"| {r.cycle} | {r.proposed_role} | {int(r.candidate_result_fixtures)} |" for r in target_roles.itertuples(index=False))
    sel_lines='\n'.join(f"| {r.selection_strategy} | {r.candidate_configuration_count} | {r.changed_candidate_date_configuration_jobs} | {r.candidate_forecast_rows_to_refresh} | {r.candidate_forecast_rows_directly_reusable} | {r.candidate_forecast_rows_requiring_new_predictions} |" for r in sel.itertuples(index=False))
    config_lines='\n'.join(f"| {r.configuration_id} | {int(r.changed_date_config_jobs)} | {int(r.changed_forecast_rows)} | {r.min_affected_date or '—'} | {r.max_affected_date or '—'} |" for r in cfgsummary.itertuples(index=False) if r.changed_date_config_jobs)
    doc=f'''# Study 5 — Flagged-Cycle Exclusion Sensitivity Preflight (Task 35B)

## Verification and frozen rule

The frozen scientific manifest and Task 31–35 artifact manifests passed verification. The Task 31 benchmark-script amendment was validated through its separate frozen amendment record. No model fits, predictions, dataset changes or protocol edits were performed.

The only registered genuinely incomplete scored cycle is **{flag['competition']} — {flag['cycle']}** ({flag['candidate_scored_rows']} scored match rows, {flag['first_date']} to {flag['last_date']}). The documented reason is that one awarded 2020/21 WSL fixture has no played regulation score and is omitted from the played-score candidate archive. The sensitivity removes every archived WSL 2020/21 row from WSL training histories; it does not remove valid played-score rows from the primary analysis and does not reclassify other cycles whose completeness is unverified.

The OOS and initial validation fixture sets remain unchanged. The flagged cycle itself is not a Study 5 validation/OOS fold. WSL frozen evaluation cycles are:

| Cycle | Frozen role | Evaluation fixtures |
|---|---|---:|
{role_lines}

For every prediction date, same-day/future matches remain excluded, weights are recomputed by the frozen configuration, zero/nonpositive-weight rows are removed before team universe, ESS and fingerprint construction, and only the positive weighted payload enters exact equivalence. WSL validation selection must be rerun under both the 40-fixture primary and 100-fixture sensitivity with the frozen 80% fraction, candidate sets, ties and no-fallback rule. Fixed selection is reselected from the initial validation cycle; rolling selectors use only the immediately preceding completed cycle. OOS fixtures never select configurations.

## Fingerprint and prediction impact

The preflight recomputed existing fingerprints for every WSL date/configuration and confirmed agreement with archived Task 32 fingerprints before applying the exclusion. It then removed the flagged cycle and recomputed input and weighted-fit fingerprints without fitting. **{workload['changed_date_configuration_jobs']} of {workload['date_configuration_jobs']}** WSL date/configuration inputs change. The affected configuration/date detail is in `wsl_date_configuration_fingerprint_changes.csv`; configuration and stage totals are in the adjacent workload tables.

Affected configurations are `{', '.join(affected_cfg.index.astype(str))}`. In the forecast files, changed configurations affect **{workload['forecast_rows_to_refresh_before_exact_forecast_reuse']}** fixture/configuration rows before reuse. **{workload['forecast_rows_directly_reusable_from_exact_same_date_fixture_key']}** are backed by an archived row for the same date and canonical fixture with an exactly identical fit-cache key; **{workload['forecast_rows_requiring_new_prediction']}** need new predictions. These reuse counts require full fingerprint equality and frozen model-spec equality; configuration name alone is not a reuse criterion.

There are **{workload['unique_changed_fit_cache_keys']}** unique changed fit-cache keys. {workload['unique_changed_keys_matching_any_archived_fit_key']} match a key present in prior stored forecast records; {workload['unique_changed_keys_with_same_date_fixture_forecasts']} have exact same-date fixture forecast records. Model objects/parameters are not serialized in the repository. Therefore an elsewhere-only matching key is proof of mathematical fit equivalence but is not a loadable local fit artifact; the conservative local execution workload is **{workload['unique_fit_keys_requiring_fit_if_only_repo_artifacts_are_available']} unique fits**, with exact forecast rows reused where available. If the original external/scratch fit cache is recoverable and contains those exact fit objects, those jobs can be reused instead.

## Selection workload

The initial fixed selectors use WSL 2022/23 validation forecasts. Rolling selection for the 2023/24 OOS fold uses that same immediately preceding 2022/23 cycle; rolling selection for 2024/25 uses WSL 2023/24 forecasts. The table counts only changed selector-candidate date/configuration inputs in those frozen selection cycles.

| Selection strategy | Candidate configs | Changed candidate date/config rows | Candidate forecast rows to refresh | Exact fixture forecasts reusable | New prediction rows |
|---|---:|---:|---:|---:|---:|
{sel_lines}

After those forecasts are available, recompute candidate-specific successful intersections, 40/100 adequacy, fixed selections and chronological rolling ledgers. Re-evaluate the same fixed and rolling strategy fixture pairs with the existing OOS fixtures; preserve unavailable selections and all failure rows. Then rerun the registered statistical inference for the flagged-history sensitivity using the frozen metric, block, seed, invalid-draw and Holm rules. Do not compare the sensitivity to primary results on different fixtures without reporting the relevant paired intersection and coverage.

## Cost and limitations

The frozen runtime benchmark measured {workload['benchmark_1worker_to_2worker_wall_speedup_observed']:.2f}× wall-time speedup from one to two workers on its small representative batch. Applying the benchmark's configuration/training-size median fit times to the conservative new-fit inventory gives **{workload['estimated_two_worker_fit_minutes_ideal_parallel']:.2f} minutes of ideal two-worker fit time**. This is a fit-only planning estimate, not an end-to-end estimate: the benchmark was small, and this calculation excludes prediction calls, selection aggregation, atomic checkpointing, data serialization and registered bootstrap inference. Actual wall time will be higher. `new_fit_runtime_estimate.csv` exposes each counted fit key and timing bin.

Removing the flagged rows can change the positive-weight team universe and create additional cold-start team slots. Across changed jobs, the largest increase is {workload['max_additional_cold_start_team_slots']} fixture team slots; {workload['changed_input_jobs_with_any_cold_start_increase']} jobs have any increase. This may change optimizer convergence and forecast availability; adequacy and coverage cannot be finalized until the sensitivity is actually fitted and reselection is rerun. Selection availability will be especially sensitive to the small WSL validation common samples. No competition is selected or excluded based on observed performance.

**Preflight conclusion:** the sensitivity is computationally feasible and restricted to WSL, while the repository-only conservative inventory is {workload['unique_fit_keys_requiring_fit_if_only_repo_artifacts_are_available']} unique fit jobs plus {workload['forecast_rows_requiring_new_prediction']} new prediction rows. Task 35B does not begin those fits.
'''
    DOC.write_text(doc)
    return {'flagged_cycle':flag,'affected_configurations':affected_cfg.index.astype(str).tolist(),
        'changed_date_configuration_jobs':workload['changed_date_configuration_jobs'],'workload':workload,
        'selection_strategies':sel.to_dict(orient='records')}


if __name__=='__main__':main()
