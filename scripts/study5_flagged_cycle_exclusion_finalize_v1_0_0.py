#!/usr/bin/env python3
"""Final integrity and completion records for Study 5 Task 35C."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import pandas as pd
from scripts import study5_historical_window_evaluation_v1_0_0 as base

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/tables/study5_flagged_cycle_exclusion/v1.0.0'
PREF=ROOT/'results/tables/study5_flagged_cycle_exclusion_preflight/v1.0.0'
PATHS={31:ROOT/'results/tables/study5_historical_window_evaluation/v1.0.0',32:ROOT/'results/tables/study5_temporal_weighting_evaluation/v1.0.0',
 33:ROOT/'results/tables/study5_cross_season_stability/v1.0.0',34:ROOT/'results/tables/study5_explanatory_analysis/v1.0.0',35:ROOT/'results/tables/study5_statistical_inference/v1.0.0'}
DOC=ROOT/'docs/study5_flagged_cycle_exclusion_v1.0.0.md';NB=ROOT/'notebooks/29_study5_flagged_cycle_exclusion.ipynb'
FIG=ROOT/'results/figures/study5_flagged_cycle_exclusion_v1.0.0/wsl_performance_coverage.png'
SCRIPTS=[ROOT/'scripts/study5_flagged_cycle_exclusion_execution_v1_0_0.py',ROOT/'scripts/study5_flagged_cycle_exclusion_analysis_v1_0_0.py',Path(__file__).resolve()]

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def verify_manifest(p):
 m=json.loads(p.read_text());bad=[]
 for r in m.get('artifacts',[]):
  q=ROOT/r['path']
  if not q.is_file() or sha(q)!=r['sha256']:bad.append(r['path'])
 for r in m.get('source_manifests',[]):
  q=ROOT/r['path']
  if not q.is_file() or sha(q)!=r['sha256']:bad.append(r['path'])
 if bad:raise RuntimeError(f'Artifact manifest failed {p}: {bad[:8]}')
 return {'path':str(p.relative_to(ROOT)),'sha256':sha(p),'artifact_count':len(m.get('artifacts',[])),'status':'PASS'}

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 manifests={f'task{n}':verify_manifest(p/'artifact_integrity_manifest.json') for n,p in PATHS.items()}
 manifests['task35b']=verify_manifest(PREF/'artifact_integrity_manifest.json')
 scientific=base.verify_scientific_manifest()
 ex=json.loads((OUT/'execution_summary.json').read_text());fc=pd.read_parquet(OUT/'wsl_validation_oos_predictions.parquet')
 if len(fc)!=7920 or fc.duplicated(['cycle','prediction_date','configuration_id','fixture_key']).any():raise RuntimeError('WSL forecast rows or uniqueness failed')
 cyc_counts=fc.drop_duplicates(['cycle','fixture_key']).groupby('cycle').size().to_dict()
 if cyc_counts!={'2022/23':132,'2023/24':132,'2024/25':132}:raise RuntimeError(f'WSL fixture cycle coverage mismatch: {cyc_counts}')
 predate=pd.read_csv(PREF/'wsl_date_configuration_fingerprint_changes.csv',keep_default_na=False)
 actual=fc.groupby(['cycle','prediction_date','configuration_id'],as_index=False).agg(fit_cache_key=('fit_cache_key','first'))
 aligned=predate.merge(actual,on=['cycle','prediction_date','configuration_id'],suffixes=('_preflight','_actual'),how='outer',indicator=True,validate='one_to_one')
 if not aligned._merge.eq('both').all() or not aligned.fit_cache_key_after.astype(str).eq(aligned.fit_cache_key.astype(str)).all():
  raise RuntimeError('Task35B-to-Task35C exact fit-key alignment failed')
 if int((~fc.forecast_exact_reused.astype(bool)).sum())!=int(ex['new_prediction_rows']):raise RuntimeError('New prediction row count does not reconcile with forecast archive')
 primary=pd.read_parquet(PATHS[32]/'oos_predictions.parquet')
 primary=primary[(primary.gender.eq('women'))&(primary.competition_code.eq('WSL'))].copy()
 support=[]
 for label,d in [('primary',primary),('flagged_cycle_exclusion',fc[fc.cycle.isin(['2023/24','2024/25'])])]:
  for (cid,cycle),g in d.groupby(['configuration_id','cycle'],sort=True):
   row={'scenario':label,'configuration_id':cid,'cycle':cycle,'fixture_rows':len(g),
    'cold_start_fixture_rows':int(pd.to_numeric(g.prediction_team_cold_starts,errors='coerce').fillna(0).gt(0).sum())}
   for col in ('training_matches','positive_weight_teams','competition_weighted_ess','home_training_observations','away_training_observations',
               'home_team_ess','away_team_ess','realized_positive_history_span_days'):
    values=pd.to_numeric(g[col],errors='coerce').dropna()
    row[col+'_min']=float(values.min()) if len(values) else None;row[col+'_median']=float(values.median()) if len(values) else None
    row[col+'_p10']=float(values.quantile(.1)) if len(values) else None;row[col+'_p90']=float(values.quantile(.9)) if len(values) else None
   support.append(row)
 pd.DataFrame(support).to_csv(OUT/'wsl_training_support_diagnostics.csv',index=False,lineterminator='\n')
 dt=pd.to_datetime(fc.prediction_date,errors='raise');last=pd.to_datetime(fc.training_last_date,errors='coerce')
 if ((last.notna())&(last>=dt)).any():raise RuntimeError('Same-day/future training history detected')
 ledger=pd.read_csv(OUT/'wsl_fixed_rolling_selection_ledger.csv')
 if not ledger.no_future_information.all():raise RuntimeError('Chronological ledger has a leakage flag')
 f=ledger[ledger.oos_fold_index.eq(1)].pivot(index=['strategy','adequacy_threshold'],columns='selector',values='selected_configuration')
 if not f['fixed'].fillna('').equals(f['rolling'].fillna('')):raise RuntimeError('First-fold fixed/rolling selections differ')
 boot=pd.read_csv(OUT/'bootstrap_inference_flagged_cycle_exclusion.csv')
 if len(boot)!=800 or set(boot.family.unique())!={'H1','H2','H3','C1','C2'}:raise RuntimeError('Registered bootstrap contrast-family coverage failed')
 suppressed=((boot.bootstrap_invalid_replicates/boot.bootstrap_replicates_requested)>.05)&boot.bootstrap_p_value.notna()
 if suppressed.any():raise RuntimeError('Bootstrap inference should be suppressed for >5% invalid replicates')
 pre=json.loads((PREF/'workload_summary.json').read_text())
 if ex['new_unique_fit_keys']!=pre['unique_fit_keys_requiring_fit_if_only_repo_artifacts_are_available'] or ex['new_prediction_rows']!=pre['forecast_rows_requiring_new_prediction']:
  raise RuntimeError('Task35B forecast/fit workload discrepancy not reconciled')
 checks={'status':'PASS','scientific_manifest':scientific,'previous_artifact_manifests':manifests,'forecast_rows':len(fc),
  'cycle_fixture_counts':{str(k):int(v) for k,v in cyc_counts.items()},'same_day_future_training_checks':'PASS','chronological_selection_checks':'PASS',
  'task35b_exact_fit_key_alignment':'PASS','new_prediction_row_reconciliation':'PASS',
  'first_fold_fixed_rolling_agreement':'PASS','registered_bootstrap_rows':len(boot),'bootstrap_invalid_suppression':'PASS',
  'preflight_vs_actual_fit_keys_match':True,'preflight_vs_actual_new_prediction_rows_match':True,'primary_artifacts_preserved':True,'protocol_preserved':True}
 (OUT/'final_validation_report.json').write_text(json.dumps(checks,indent=2,sort_keys=True)+'\n')
 completion={'task':'Task 35C — Execute Flagged-Cycle Exclusion Sensitivity','registered_sensitivity':'flagged_cycle_exclusion',
  'status':'complete','completion_record_is_separate_from_frozen_task35_registry':True,'cycle_excluded_from_training_only':'women / WSL / 2020/21',
  'evaluation_fixtures_preserved':True,'new_unique_fit_keys':ex['new_unique_fit_keys'],'new_prediction_rows':ex['new_prediction_rows'],
  'unchanged_forecast_rows_reused':ex['unchanged_forecast_rows_reused'],'exact_equivalent_forecast_rows_reused':ex['exact_equivalent_forecast_rows_reused'],
  'fit_failures':ex['fit_failures'],'prediction_failure_calls':ex['prediction_failures'],'no_fit_retries':True,
  'validation_reselection_complete':True,'rolling_selection_and_leakage_checks_passed':True,'registered_inference_complete':True,
  'primary_analysis_modified':False,'protocol_modified':False,'new_data_acquired':False,
  'verified_input_manifests':manifests,'scientific_manifest_sha256':sha(ROOT/'results/tables/study5_research_protocol/v1.0.0/reproducibility_manifest.json')}
 (OUT/'flagged_cycle_exclusion_completion_record.json').write_text(json.dumps(completion,indent=2,sort_keys=True)+'\n')
 # Hash every new deliverable, including source, report, notebook and figure; omit only this manifest itself.
 files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_integrity_manifest.json']+[DOC,NB,FIG,*SCRIPTS]
 unique={str(p.resolve()):p for p in files}
 artifacts=[]
 for p in sorted(unique.values(),key=lambda x:str(x)):
  artifacts.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p)})
 manifest={'task':'Task 35C flagged-cycle exclusion sensitivity','protocol_version':'1.0.0','artifacts':artifacts,
  'artifact_count':len(artifacts),'verified_input_manifests':[{'path':v['path'],'sha256':v['sha256'],'status':'PASS'} for v in manifests.values()],
  'scientific_manifest':{'path':'results/tables/study5_research_protocol/v1.0.0/reproducibility_manifest.json',
   'sha256':sha(ROOT/'results/tables/study5_research_protocol/v1.0.0/reproducibility_manifest.json'),'status':'PASS'},
  'workers':2,'rng':'PCG64','bootstrap_replicates':10000,'fitting_retries':0,'generated_utc':pd.Timestamp.now(tz='UTC').isoformat()}
 (OUT/'artifact_integrity_manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
 # Read back the just-created manifest and verify the full output set.
 verified=verify_manifest(OUT/'artifact_integrity_manifest.json')
 print(json.dumps({'status':'complete','artifacts':len(artifacts),'verified':verified,'checks':checks},indent=2))

if __name__=='__main__':main()
