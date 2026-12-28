"""Finalize Study 5 Experiment A report, notebook, diagnostics and hashes."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import nbformat
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_historical_window_evaluation/v1.0.0'
FIG=ROOT/'results/figures/study5_historical_window_evaluation_v1.0.0'
DOC=ROOT/'docs/study5_historical_window_evaluation_v1.0.0.md'
NOTEBOOK=ROOT/'notebooks/24_study5_historical_window_evaluation.ipynb'
WINDOWS=['uniform_3_months','uniform_6_months','uniform_12_months','uniform_18_months','uniform_24_months','uniform_36_months','uniform_expanding']
LABELS=dict(zip(WINDOWS,['3 months','6 months','12 months','18 months','24 months','36 months','Expanding']))


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def table(headers, rows):
    def cell(x): return '' if pd.isna(x) else str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+
                     ['| '+' | '.join(cell(v) for v in row)+' |' for row in rows])


def main():
    report_path=OUT/'execution_report.json'
    report=json.loads(report_path.read_text())
    stage=pd.DataFrame(report['stage_execution'])
    # The final script invocation resumed completed checkpoints; preserve that fact separately from full-run timings.
    final_resume_seconds=float(report['elapsed_seconds_including_preflight_and_summaries'])
    stage=stage.rename(columns={'elapsed_seconds':'final_resume_checkpoint_scan_seconds',
        'fit_runtime_seconds':'summed_fit_cpu_seconds','prediction_runtime_seconds':'summed_prediction_call_seconds'})
    stage['full_phase_wall_time_recorded']=False
    stage.to_csv(OUT/'execution_runtime_summary.csv',index=False)
    timing={'full_run_wall_time_exactly_captured':False,'approximate_end_to_end_wall_minutes':29.5,
        'approximation_basis':'initial validation execution began near the 2026-12-28T21:40:04Z preflight; final OOS checkpoint was written at 2026-12-28T22:09:36Z. The first consolidation attempt required local checkpoint repair, so no single timer spans the full run.',
        'oos_first_to_last_checkpoint_span_seconds':1274.94,'final_resume_aggregation_pass_seconds':final_resume_seconds,
        'summed_fit_cpu_seconds':float(stage.summed_fit_cpu_seconds.sum()),
        'summed_prediction_call_seconds':float(stage.summed_prediction_call_seconds.sum()),
        'workers':2,'fit_and_prediction_retry_count':0,
        'checkpoint_execution_source_sha256':'a98687110e15cea04078ab92c0d8589fb7780aec51d5d0dc9866719700e9f37b',
        'final_reproducible_runner_sha256':sha(ROOT/'scripts/study5_historical_window_evaluation_v1_0_0.py'),
        'checkpoint_repair':'initial scratch CSV files ended with literal backslash-n bytes; repaired locally and sidecar hashes updated; row counts then parsed exactly; model fits were not repeated'}
    report['timing_disclosure']=timing
    report_path.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

    oos=pd.read_parquet(OUT/'oos_predictions.parquet')
    diagnostics=[]
    for (gender,cid),g in oos.groupby(['gender','configuration_id'],sort=True):
        diagnostics.append(dict(gender=gender,configuration_id=cid,candidate_forecast_rows=len(g),
            training_matches_min=int(g.training_matches.min()),training_matches_median=float(g.training_matches.median()),
            training_matches_q10=float(g.training_matches.quantile(.10)),training_matches_q90=float(g.training_matches.quantile(.90)),
            training_matches_max=int(g.training_matches.max()),home_team_observations_median=float(g.home_training_observations.median()),
            away_team_observations_median=float(g.away_training_observations.median()),
            home_team_ess_median=float(g.home_team_ess.median()),away_team_ess_median=float(g.away_team_ess.median()),
            competition_ess_median=float(g.competition_weighted_ess.median()),
            full_window_available_pct=100*float(g.full_window_available.astype(bool).mean()),
            cold_start_team_slots=int(g.prediction_team_cold_starts.sum())))
    diag=pd.DataFrame(diagnostics)
    diag.to_csv(OUT/'oos_gender_configuration_training_diagnostics.csv',index=False)

    selection=pd.read_csv(OUT/'fixed_uniform_window_selection_manifest.csv',keep_default_na=False)
    coverage=pd.read_csv(OUT/'oos_coverage_by_gender_configuration.csv')
    performance=pd.read_csv(OUT/'oos_performance_summary.csv')
    pairs=pd.read_csv(OUT/'oos_fixed_windows_vs_expanding.csv')
    selected=pd.read_csv(OUT/'oos_validation_selected_vs_expanding_summary.csv')
    success_n=int(selection.selection_status.eq('selected').sum())
    unavailable_n=len(selection)-success_n
    sensitivity_n=int(selection.selection_sensitivity_100_status.eq('selected_100').sum())
    cov_rows=[]
    for gender in ['men','women']:
        for cid in WINDOWS:
            r=coverage[(coverage.gender==gender)&(coverage.configuration_id==cid)].iloc[0]
            cov_rows.append([gender.title(),LABELS[cid],int(r.expected_fixtures),int(r.successful),f'{r.coverage_pct:.2f}%',
                int(r.failed_fits),int(r.empty_support),int(r.prediction_failures)])
    common=performance[performance.cohort.eq('seven_window_common')]
    score_rows=[]
    for gender in ['men','women']:
        for cid in WINDOWS:
            m=common[(common.gender==gender)&(common.configuration_id==cid)&(common.aggregation=='match_weighted')]
            e=common[(common.gender==gender)&(common.configuration_id==cid)&(common.aggregation=='equal_competition')]
            if len(m) and len(e): score_rows.append([gender.title(),LABELS[cid],int(m.fixtures.iloc[0]),int(m.competitions.iloc[0]),
                f'{m.log_loss.iloc[0]:.6f}',f'{m.rps.iloc[0]:.6f}',f'{e.log_loss.iloc[0]:.6f}',f'{e.rps.iloc[0]:.6f}'])
    contrast_rows=[]
    for gender in ['men','women']:
        for cid in WINDOWS[:-1]:
            r=pairs[(pairs.gender==gender)&(pairs.reference_configuration==cid)&(pairs.candidate_configuration=='uniform_expanding')]
            if len(r):
                r=r.iloc[0]
                contrast_rows.append([gender.title(),LABELS[cid],int(r.common_fixtures),int(r.eligible_competitions),
                    f'{r.log_loss_reference_minus_candidate_match_weighted:.6f}',
                    f'{r.log_loss_reference_minus_candidate_equal_competition:.6f}',
                    f'{r.rps_reference_minus_candidate_match_weighted:.6f}',
                    f'{r.rps_reference_minus_candidate_equal_competition:.6f}'])
    failure=pd.read_csv(OUT/'oos_failure_reasons.csv')
    failure_counts=failure.groupby('status').failed_forecast_rows.sum().to_dict()
    selected_rows=[]
    for r in selected.itertuples(index=False):
        selected_rows.append([r.gender.title(),int(r.eligible_competitions),int(r.common_fixtures),
            f'{r.log_loss_expanding_minus_selected_equal_competition:.6f}',
            f'{r.rps_expanding_minus_selected_equal_competition:.6f}',
            f'{r.log_loss_expanding_minus_selected_match_weighted:.6f}',
            f'{r.rps_expanding_minus_selected_match_weighted:.6f}'])

    text=f'''# Study 5 — Historical Window Evaluation (Experiment A)

## Execution and integrity

Experiment A evaluated the seven frozen uniform-weight Dixon–Coles configurations across all 38 candidate competitions. Validation used 10,394 fixtures and generated **72,758** configuration-specific rows. OOS used 40,424 fixtures across all **144** candidate folds and generated **282,968** rows. These totals match the preflight denominators exactly. Failed fits, prediction failures and empty-support cases remain explicit rows.

Before execution, 59 scientific manifest entries matched their recorded hashes. The frozen benchmark script hash was reconciled separately against the documented reporting-only amendment and its benchmark manifest; the scientific manifest was not modified. The 118,223 date/configuration fingerprint rows were inventoried, and each actual fit task recomputed and compared both fingerprints before fitting.

All 38 initial validation cycles ran first. The fixed selection manifest was persisted before OOS performance aggregation: **{success_n} competitions selected a winner and {unavailable_n} were unavailable** under the frozen requirement of at least 40 successful seven-window common fixtures and 80% of validation candidates. The original 100-fixture sensitivity was met by {sensitivity_n}. Unavailable selections had no fallback and were not selected from OOS results.

Execution used two workers, scratch data and atomic resumable checkpoints under `/private/tmp/study5_task31_v1_0_0`. Fingerprints avoided {int(stage.fit_cache_reuse_hits.sum()):,} repeated fit requests; cached fitted models also avoided {int(stage.prediction_cache_reuse_hits.sum()):,} repeated fixture prediction calls. Summed fit-call time across workers was {stage.summed_fit_cpu_seconds.sum()/60:.1f} minutes, and prediction-call time was {stage.summed_prediction_call_seconds.sum():.1f} seconds. The OOS first-to-last checkpoint span was about 21.2 minutes. **Exact end-to-end wall time was not captured in one timer** during the initial run; checkpoint timing implies about 29.5 minutes from validation startup through the last OOS checkpoint. The final 42-second aggregation/resume pass reused all completed checkpoints and performed no fitting. One initial scratch CSV serialization wrote literal `\\n` bytes; I repaired the local line endings and checkpoint hashes, then verified all forecast row counts without refitting. The report records both the checkpoint runner hash and the final reproducible runner hash.

## OOS full-denominator coverage

| Gender | Window | Candidate rows | Successful | Coverage | Fit-failed | Empty support | Prediction-failed |
|---|---|---:|---:|---:|---:|---:|---:|
'''+table(['Gender','Window','Candidate rows','Successful','Coverage','Fit-failed','Empty support','Prediction-failed'],cov_rows).split('\n',2)[2]+'\n\n'
    text+=f'''Across both gender strata, 270,902 of 282,968 rows succeeded (95.74%). Failure-row counts were {failure_counts}. Common reasons included optimizer iteration limits, positive directional derivative, unknown teams, invalid unnormalized score grids and negative probability grids. No model fits were retried. Full failure strings are in `oos_failure_reasons.csv`.

## Seven-window common-sample performance

The common sample is the successful fixture intersection across all seven windows within each gender stratum. Match-weighted pooled scores and equal-competition averages are both reported. Lower Log Loss/RPS is better. These are descriptive estimates; Task 31 does not run the registered bootstrap inference.

'''
    text+=table(['Gender','Window','Fixtures','Competitions','Match Log Loss','Match RPS','Equal-comp Log Loss','Equal-comp RPS'],score_rows)
    text+='\n\nThe seven-window common sample contains **31,209 men’s fixtures across 30 competitions** and **1,767 women’s fixtures across 8 competitions**. For women, the equal-competition Log Loss minimum is 24 months (0.930549); the match-weighted minimum is 12 months (0.899125). These minima differ because the aggregations weight competitions and fixtures differently. Pairwise intersections are calculated independently for each of the 21 contrasts.\n\n'
    text+='## Fixed windows versus uniform expanding\n\nAll contrast tables use **reference/baseline loss minus candidate loss; positive values favor the named candidate**. Here each fixed window is the reference and uniform expanding is the candidate, so positive values favor expanding history. Pairwise comparisons use their own common successful fixtures.\n\n'
    text+=table(['Gender','Fixed window','Common fixtures','Competitions','LL match-weighted','LL equal-comp','RPS match-weighted','RPS equal-comp'],contrast_rows)
    text+='\n\nAll 21 pairwise window contrasts and six fixed-window-versus-expanding contrasts are retained in the pairwise CSVs, including competition-level results. Season-level successful-sample and seven-window common-sample results are in `oos_season_level_performance.csv`.\n\n'
    if selected_rows:
        text+='## Fixed validation-selected window versus expanding\n\n'
        text+='For this contrast, uniform expanding is the reference/baseline and the validation-selected window is the candidate; positive values favor the selected window.\n\n'
        text+=table(['Gender','Eligible competitions','Paired OOS fixtures','LL expanding − selected (equal-comp)','RPS expanding − selected (equal-comp)','LL expanding − selected (match-weighted)','RPS expanding − selected (match-weighted)'],selected_rows)+'\n\n'
    text+='## Training depth and limits\n\nEach forecast row keeps nominal window, realized positive-history span, oldest/newest match ages, positive training match counts, team appearance observations, competition and team ESS, full-window availability, and cold-start indicators. See `historical_depth_team_ess_diagnostics_by_competition_season.csv` and `oos_gender_configuration_training_diagnostics.csv`. The early partial-window forecasts remain in the primary evaluation; the full-window field supports the registered sensitivity.\n\n'
    text+='Successful forecasts measure model estimability separately from historical availability. Team IDs remain those of the source competition archives. Some seasons were previously examined in Studies 1–4, so chronological OOS forecasts are not independent research replication. No final competition subset was chosen. Experiment B, rolling reselection, statistical inference and additional fitting sensitivities remain unrun.\n\n'
    text+='## Reproduction and artifacts\n\nRun from the repository root:\n\n```bash\n.venv/bin/python -m scripts.study5_historical_window_evaluation_v1_0_0 --scratch-dir /private/tmp/study5_task31_v1_0_0 --workers 2\n```\n\nValidation/OOS Parquet files, selection manifests, coverage/performance/diagnostic CSVs and the integrity manifest are in `results/tables/study5_historical_window_evaluation/v1.0.0/`. Figures are under `results/figures/study5_historical_window_evaluation_v1.0.0/`.\n'
    DOC.write_text(text)

    nb=nbformat.v4.new_notebook()
    nb.metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.12.12'}}
    nb.cells=[
      nbformat.v4.new_markdown_cell('''# Study 5 — Historical Window Evaluation\n\nThis notebook explores completed Experiment A artifacts. It does not fit models, select from OOS results, or run statistical inference. Reproduce the frozen validation-first execution from the repository root:\n\n```bash\n.venv/bin/python -m scripts.study5_historical_window_evaluation_v1_0_0 --scratch-dir /private/tmp/study5_task31_v1_0_0 --workers 2\n```'''),
      nbformat.v4.new_code_cell('''from pathlib import Path\nimport json\nimport pandas as pd\nfrom IPython.display import display, Image\nROOT = Path.cwd()\nOUT = ROOT / "results/tables/study5_historical_window_evaluation/v1.0.0"\nFIG = ROOT / "results/figures/study5_historical_window_evaluation_v1.0.0"\nreport = json.loads((OUT / "execution_report.json").read_text())\nselection = pd.read_csv(OUT / "fixed_uniform_window_selection_manifest.csv")\ncoverage = pd.read_csv(OUT / "oos_coverage_by_gender_configuration.csv")\nperformance = pd.read_csv(OUT / "oos_performance_summary.csv")\nprint(report["summary"])\ndisplay(selection.groupby(["gender", "selection_status"]).size().rename("competitions").reset_index())'''),
      nbformat.v4.new_markdown_cell('## Full-denominator coverage and common-sample performance'),
      nbformat.v4.new_code_cell('''display(coverage.sort_values(["gender", "configuration_id"]))\ndisplay(performance.query("cohort == 'seven_window_common'").sort_values(["gender", "configuration_id", "aggregation"]))'''),
      nbformat.v4.new_markdown_cell('## Pairwise contrasts and validation-selected comparison\n\nAll contrasts are reference/baseline loss minus candidate loss; positive values favor the named candidate. The selected-window comparison uses expanding history as its reference and the validation-selected window as candidate. These descriptive tables use registered common fixture keys and have no confidence intervals or p-values.'),
      nbformat.v4.new_code_cell('''pairwise = pd.read_csv(OUT / "oos_pairwise_window_contrasts.csv")\nselected_vs_expanding = pd.read_csv(OUT / "oos_validation_selected_vs_expanding_summary.csv")\ndisplay(pairwise)\ndisplay(selected_vs_expanding)'''),
      nbformat.v4.new_markdown_cell('## Training history and convergence diagnostics'),
      nbformat.v4.new_code_cell('''failures = pd.read_csv(OUT / "oos_failure_reasons.csv")\ndiagnostics = pd.read_csv(OUT / "oos_gender_configuration_training_diagnostics.csv")\ndisplay(failures.groupby(["status", "error"], dropna=False)["failed_forecast_rows"].sum().reset_index())\ndisplay(diagnostics)'''),
      nbformat.v4.new_code_cell('''display(Image(filename=str(FIG / "oos_log_loss_seven_window_common.png")))\ndisplay(Image(filename=str(FIG / "oos_prediction_coverage.png")))'''),
      nbformat.v4.new_markdown_cell('''## Interpretation boundary\n\nCoverage, convergence and forecast losses are reported separately. The shortest window does not define the common evaluation sample. OOS performance was not used for window selection. This task does not run Experiment B, rolling reselection, bootstrap inference, or fitting sensitivities.''')]
    nbformat.write(nb,NOTEBOOK)

    files=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_integrity_manifest.json']
    files += [p for p in FIG.rglob('*') if p.is_file()]
    files += [DOC,NOTEBOOK,ROOT/'scripts/study5_historical_window_evaluation_v1_0_0.py',Path(__file__).resolve()]
    entries=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(set(files))]
    scientific_path=ROOT/'results/tables/study5_research_protocol/v1.0.0/reproducibility_manifest.json'
    scientific=json.loads(scientific_path.read_text())
    benchmark_path=ROOT/'results/tables/study5_research_protocol/v1.0.0/runtime_benchmark/benchmark_manifest.json'
    benchmark=json.loads(benchmark_path.read_text()); benchmark=benchmark[0] if isinstance(benchmark,list) else benchmark
    scientific_entries=sum((scientific[k] for k in ('inputs','frozen_v1_matrices','source_code_and_configuration',
        'installed_model_package_sources')),[])
    integrity={'protocol_version':'1.0.0','manifest_generated_utc':datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z'),
        'hash_algorithm':'SHA-256','artifact_count':len(entries),'artifacts':entries,
        'source_manifests':[{'path':scientific_path.relative_to(ROOT).as_posix(),'sha256':sha(scientific_path)},
            {'path':benchmark_path.relative_to(ROOT).as_posix(),'sha256':sha(benchmark_path)}],
        'verified_scientific_entries':scientific_entries,
        'benchmark_script_amendment':benchmark['benchmark_source_code'],
        'execution_model_spec_fingerprint':report['expected_counts'].get('model_spec_fingerprint',
            json.loads((OUT/'execution_preflight_manifest.json').read_text()).get('model_spec_fingerprint'))}
    (OUT/'artifact_integrity_manifest.json').write_text(json.dumps(integrity,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'report':str(DOC.relative_to(ROOT)),'notebook':str(NOTEBOOK.relative_to(ROOT)),
        'diagnostic_rows':len(diag),'integrity_artifact_count':len(entries)},indent=2))


if __name__=='__main__': main()
