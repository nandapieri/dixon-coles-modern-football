"""Freeze Study 5 v1.0.0 only after the read-only integrity validator passes."""
from __future__ import annotations
import hashlib
import importlib.metadata
import inspect
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'config/study5_protocol_v1.0.0.json'
PROTOCOL=ROOT/'docs/study5_research_protocol_v1.0.0.md'
SAP=ROOT/'docs/study5_statistical_analysis_plan_v1.0.0.md'
V1=ROOT/'results/tables/study5_research_protocol/v1.0.0'
MANIFEST=V1/'reproducibility_manifest.json'
REPORT_JSON=V1/'protocol_validation_report.json'
REPORT_MD=V1/'protocol_validation_report.md'


def digest(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def file_record(relative: str, role: str) -> dict:
    path=ROOT/relative
    if not path.is_file(): raise FileNotFoundError(f'Missing frozen manifest input: {relative}')
    return {'path':relative,'sha256':digest(path),'bytes':path.stat().st_size,'role':role}


def freeze() -> dict:
    from scripts.validate_study5_protocol_v1_0_0 import validate
    pre=validate()
    if pre.get('status')!='PASS': raise RuntimeError('Pre-freeze protocol checks did not pass')
    timestamp=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    head=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True,check=True).stdout.strip()
    cfg=json.loads(CONFIG.read_text())
    if cfg.get('freeze_state')!='candidate_pending_validation': raise RuntimeError('Protocol is not a pending freeze candidate')
    cfg['freeze_state']='frozen'
    cfg['freeze_timestamp_utc']=timestamp
    cfg['freeze_repository_head']=head
    CONFIG.write_text(json.dumps(cfg,indent=2,ensure_ascii=False)+'\n')
    protocol_text=PROTOCOL.read_text()
    old='**Freeze state:** candidate pending integrity validation. The companion validator must pass before this protocol is marked frozen. **No Study 5 validation or OOS experiment is included in this freeze.**'
    new=f'**Freeze state:** frozen v1.0.0 at {timestamp} after all registered pre-freeze integrity checks passed. **No Study 5 validation or OOS experiment is included in this freeze.**'
    if protocol_text.count(old)!=1: raise RuntimeError('Protocol freeze marker was not found exactly once')
    PROTOCOL.write_text(protocol_text.replace(old,new))
    sap_text=SAP.read_text()
    old_sap='**Freeze state:** candidate pending integrity validation. No accuracy or OOS result can amend this plan.'
    new_sap=f'**Freeze state:** frozen v1.0.0 at {timestamp}. No accuracy or OOS result can amend this plan.'
    if sap_text.count(old_sap)!=1: raise RuntimeError('SAP freeze marker was not found exactly once')
    SAP.write_text(sap_text.replace(old_sap,new_sap))
    post=validate()
    if post.get('status')!='PASS': raise RuntimeError('Post-freeze integrity check did not pass')
    report={**post,'freeze_timestamp_utc':timestamp,'repository_head_at_freeze':head,
            'frozen_protocol':'docs/study5_research_protocol_v1.0.0.md',
            'frozen_statistical_analysis_plan':'docs/study5_statistical_analysis_plan_v1.0.0.md',
            'validation_script':'scripts/validate_study5_protocol_v1_0_0.py',
            'model_fitting_performed':False,'predictive_metrics_calculated':False}
    REPORT_JSON.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    lines=['# Study 5 protocol v1.0.0 validation report','',f'**Status:** PASS — frozen {timestamp}.','',
           '## Integrity checks','']
    lines.extend(f'- {x}' for x in post['checks'])
    lines += ['', '## Frozen counts','',
      '- 38 candidate competitions: 30 men and 8 women.',
      '- 144 candidate OOS folds: 120 men and 24 women.',
      '- 20 unique configurations.',
      f"- {post['counts']['fit_fingerprint_groups']:,} unique weighted-history fingerprints across the full preflight inventory.",
      f"- Validation-only benchmark design: {post['counts']['benchmark_logical_fit_requests']} configuration/date requests, {post['counts']['benchmark_unique_fit_cache_keys']} complete fit-cache keys in the representative slice.",
      '', 'No model fit, prediction, accuracy calculation or OOS experiment was performed during protocol validation.']
    REPORT_MD.write_text('\n'.join(lines)+'\n')

    # Data files and previous-version artifacts are pinned separately from source code.
    inputs=[
      ('data/processed/matches_extended.csv','men European result archive'),
      ('data/processed/international_matches_candidates.csv','men international result archive'),
      ('results/tables/study3_protocol/frozen_competition_sample.csv','Study 3 frozen competition IDs'),
      ('data/processed/womens_matches_candidates.csv','women result archive'),
      ('config/study3_protocol.json','prior-study cohort provenance'),
      ('config/study4_protocol.json','women cohort provenance'),
      ('results/tables/study5_historical_availability/competition_availability.csv','Task 28 cycle availability ledger'),
      ('results/tables/study5_historical_availability/evaluation_feasibility.csv','Task 28 fold feasibility'),
      ('results/tables/study5_short_window_availability/fixture_window_availability.csv','Task 28B fixture/window audit source'),
      ('results/tables/study5_short_window_availability/seasonal_gap_summary.csv','Task 28B seasonal gap source'),
      ('results/tables/study5_short_window_availability/seasonal_monthly_coverage.csv','Task 28B seasonal coverage source'),
      ('results/tables/study5_short_window_availability/candidate_fixture_intersections.csv','Task 28B candidate intersection source'),
      ('docs/study5_research_protocol_draft.md','preserved v0.1 protocol'),
      ('docs/study5_statistical_analysis_plan_draft.md','preserved v0.1 SAP'),
      ('docs/study5_research_protocol_v0.2.md','preserved v0.2 protocol'),
      ('docs/study5_statistical_analysis_plan_v0.2.md','preserved v0.2 SAP'),
      ('docs/study5_protocol_revision_summary_v0.2.md','preserved v0.2 revision record'),
      ('scripts/study5_protocol_preflight.py','preserved v0.1 preflight code'),
    ]
    for path in sorted((ROOT/'results/tables/study5_research_protocol/v0.2').glob('*')):
        if path.is_file(): inputs.append((path.relative_to(ROOT).as_posix(),'preserved v0.2 preflight matrix'))
    input_files=[file_record(p,role) for p,role in inputs]
    source_paths=[
      'config/study5_protocol_v1.0.0.json','docs/study5_research_protocol_v1.0.0.md',
      'docs/study5_statistical_analysis_plan_v1.0.0.md','scripts/validate_study5_protocol_v1_0_0.py',
      'scripts/freeze_study5_protocol_v1_0_0.py','scripts/study5_runtime_benchmark_v1_0_0.py',
      'scripts/study5_protocol_preflight_v02.py','scripts/study5_protocol_finalize_v02.py',
      'scripts/study5_team_summary_v02.py','scripts/study5_short_window_audit.py',
      'src/dixon_coles_modern/models.py','pyproject.toml','requirements.lock.txt',
      'results/tables/study5_research_protocol/v1.0.0/protocol_validation_report.json',
      'results/tables/study5_research_protocol/v1.0.0/protocol_validation_report.md',
    ]
    source_files=[file_record(p,'protocol or benchmark source code/configuration') for p in source_paths]
    from penaltyblog.models import DixonColesGoalModel
    from penaltyblog.models.base_model import BaseGoalsModel
    package_sources=[]
    for name,obj in [('penaltyblog/models/dixon_coles.py',DixonColesGoalModel),('penaltyblog/models/base_model.py',BaseGoalsModel)]:
        path=Path(inspect.getsourcefile(obj))
        package_sources.append({'module_path':name,'installed_path':str(path),'sha256':digest(path),'bytes':path.stat().st_size})
    v1_matrix_files=[]
    for path in sorted(V1.glob('*.csv')):
        v1_matrix_files.append(file_record(path.relative_to(ROOT).as_posix(),'frozen v1.0.0 matrix'))
    versions={}
    for name in ('penaltyblog','numpy','pandas','scipy','psutil','threadpoolctl','pyarrow'):
        try: versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: versions[name]='not-installed'
    manifest={
      'manifest_version':'1.0.0','protocol_version':'1.0.0','freeze_timestamp_utc':timestamp,
      'repository_head_at_freeze':head,'hash_algorithm':'SHA-256 over exact file bytes; UTF-8 for JSON/docs and exact source CSV bytes',
      'inputs':input_files,'source_code_and_configuration':source_files,'installed_model_package_sources':package_sources,
      'frozen_v1_matrices':v1_matrix_files,
      'environment':{'python':sys.version,'platform':platform.platform(),'library_versions':versions},
      'model_configuration':cfg['model'],'study_configuration':cfg,
      'rng_seeds':cfg['inference'],'pre_freeze_validation':report,
      'preservation_statement':'All pre-existing tracked artifacts were unchanged at freeze; v0.1 and v0.2 files are explicitly hashed above.',
      'runtime_benchmark':'planned after protocol freeze; technical validation dates only; benchmark report has a separate execution manifest',
    }
    MANIFEST.write_text(json.dumps(manifest,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
    return report

if __name__=='__main__':
    result=freeze()
    print(json.dumps({'status':result['status'],'freeze_timestamp_utc':result['freeze_timestamp_utc'],
                      'repository_head_at_freeze':result['repository_head_at_freeze'],
                      'integrity_checks':len(result['checks'])},sort_keys=True))
