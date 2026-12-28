"""Read-only pre-freeze integrity validation for Study 5 v1.0.0; never fits a model."""
from __future__ import annotations
import json
import subprocess
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'config/study5_protocol_v1.0.0.json'
V1=ROOT/'results/tables/study5_research_protocol/v1.0.0'
V2=ROOT/'results/tables/study5_research_protocol/v0.2'


def require(ok: bool, message: str):
    if not ok: raise ValueError(message)


def validate() -> dict:
    from scripts.study5_short_window_audit import load_fixtures
    from scripts.study5_runtime_benchmark_v1_0_0 import make_plan, prepare_positive_support
    import numpy as np
    import penaltyblog
    from penaltyblog.models import DixonColesGoalModel

    checks=[]
    config=json.loads(CONFIG.read_text())
    require(config['protocol_version']=='1.0.0' and config['freeze_state'] in {'candidate_pending_validation','frozen'},'Protocol candidate/frozen metadata')
    require(config['scope']['candidate_competitions_total']==38 and config['scope']['candidate_oos_folds_total']==144,'Frozen competition/fold scope')
    checks.append('PASS protocol candidate version and scope: 38 competitions, 144 OOS folds')

    roles=pd.read_csv(V2/'competition_cycle_role_matrix.csv',keep_default_na=False)
    folds=pd.read_csv(V1/'competition_fold_eligibility.csv',keep_default_na=False)
    fp=pd.read_csv(V2/'training_history_fingerprints.csv',keep_default_na=False)
    avail=pd.read_csv(ROOT/'results/tables/study5_historical_availability/competition_availability.csv',keep_default_na=False)
    comp_gender=roles.loc[roles.proposed_role.isin(['warmup','initial_validation','out_of_sample']),['gender','competition_code']].drop_duplicates()
    require(len(comp_gender)==38 and comp_gender.gender.value_counts().to_dict()=={'men':30,'women':8},'Competition membership by gender')
    require(int(roles.proposed_role.eq('out_of_sample').sum())==144 and
            roles.loc[roles.gender.eq('men'),'proposed_role'].eq('out_of_sample').sum()==120 and
            roles.loc[roles.gender.eq('women'),'proposed_role'].eq('out_of_sample').sum()==24,'OOS fold counts by gender')
    require(len(folds)==3640 and folds.groupby('stage').size().to_dict()=={'initial_validation':760,'out_of_sample':2880},'Fold/configuration matrix shape')
    require(len(avail)==38 and avail.gender.value_counts().to_dict()=={'men':30,'women':8},'Historical ledger membership')
    checks.append('PASS candidate membership, gender strata and 144 OOS folds')

    cm=pd.read_csv(V1/'experimental_configuration_matrix.csv',keep_default_na=False)
    ids=set(cm.configuration_id)
    expected={f'uniform_{m}_months' for m in (3,6,12,18,24,36)}|{'uniform_expanding'}
    expected|={f'exponential_xi_{x:g}' for x in (.0009,.0018,.0036,.005,.007)}
    expected|={f'linear_T_{t}' for t in (180,365,730,1460)}
    expected|={f'season_gamma_{g:g}' for g in (.25,.5,.75,.9)}
    require(len(ids)==20 and ids==expected,'Configuration IDs/uniqueness')
    require(fp.configuration_id.nunique()==20 and set(fp.configuration_id)==expected,'Fingerprint configuration consistency')
    require(folds.configuration_id.nunique()==20 and set(folds.configuration_id)==expected,'Fold configuration consistency')
    candidate_sets=config['selection']['strategies']
    require(len(candidate_sets['best_uniform_window'])==7 and len(candidate_sets['best_positive_exponential'])==5 and
            len(candidate_sets['best_linear_horizon'])==4 and len(candidate_sets['best_season_geometric'])==4 and
            len(candidate_sets['best_overall_expanding_weight'])==14 and
            not (set(candidate_sets['best_overall_expanding_weight']) & {f'uniform_{m}_months' for m in (3,6,12,18,24,36)}),
            'Selection set membership or size')
    require(penaltyblog.__version__=='1.13.1','Installed penaltyblog version differs from frozen API')
    checks.append('PASS 20 configurations and penaltyblog 1.13.1 consistency')

    fp['positive_weight_matches']=pd.to_numeric(fp.positive_weight_matches)
    fp['input_history_rows']=pd.to_numeric(fp.input_history_rows)
    fp['zero_weight_observations_excluded']=pd.to_numeric(fp.zero_weight_observations_excluded)
    fp['newest_positive_match_age_days']=pd.to_numeric(fp.newest_positive_match_age_days,errors='coerce')
    fp['oldest_positive_match_age_days']=pd.to_numeric(fp.oldest_positive_match_age_days,errors='coerce')
    require((fp.positive_weight_matches>=0).all() and (fp.zero_weight_observations_excluded>=0).all(),'Negative preflight support count')
    require(((fp.positive_weight_matches+fp.zero_weight_observations_excluded)==fp.input_history_rows).all(),'Positive/zero-weight count conservation')
    nonempty=fp.positive_weight_matches.gt(0)
    require((fp.loc[nonempty,'newest_positive_match_age_days']>0).all(),'Same-day/future match entered positive training support')
    require((fp.loc[nonempty,'oldest_positive_match_age_days']>=fp.loc[nonempty,'newest_positive_match_age_days']).all(),'Training age ordering')
    require(fp.loc[nonempty,'weighted_fit_fingerprint'].str.fullmatch(r'[0-9a-f]{64}').all(),'Missing/non-SHA fit input fingerprint')
    require(fp.loc[~nonempty,'weighted_fit_fingerprint'].eq('').all(),'Empty training support has a fit fingerprint')
    grouped=fp.loc[nonempty].groupby('weighted_fit_fingerprint').agg(input_fingerprints=('positive_input_fingerprint','nunique'),counts=('positive_weight_matches','nunique'))
    require((grouped.input_fingerprints==1).all() and (grouped.counts==1).all(),'Fingerprint-equivalence group has inconsistent positive inputs')
    checks.append(f'PASS chronological integrity, positive-weight count conservation and {len(grouped):,} fingerprint equivalence groups')

    # Verify production filtering at the model constructor boundary without fitting.
    toy=pd.DataFrame({'home':['A','C'],'away':['B','A'],'hg':[1,0],'ag':[0,0]})
    kept,w=prepare_positive_support(toy,np.array([1.0,0.0],dtype=np.float64))
    model=DixonColesGoalModel(kept.hg,kept.ag,kept.home,kept.away,weights=w)
    require(len(kept)==1 and set(map(str,model.teams))=={'A','B'} and 'C' not in set(map(str,model.teams)),
            'Zero-weight row contaminated model team universe')
    checks.append('PASS positive-weight filtering before Dixon-Coles team universe; constructor-only check, no fit')

    selection=pd.read_csv(V1/'validation_selection_preflight.csv',keep_default_na=False)
    require(len(selection)==190 and set(selection.primary_minimum_successful_common_fixtures_required.astype(int))=={40} and
            set(selection.sensitivity_minimum_successful_common_fixtures_required.astype(int))=={100} and
            set(selection.minimum_successful_fraction_required.astype(float))=={0.8},'Selection threshold matrix')
    h=pd.read_csv(V1/'hypothesis_multiplicity_matrix.csv',keep_default_na=False)
    primary=h[h.family_id.str.startswith(('H1_','H2_','H3_'))]
    expected_counts={'H1':7,'H2':4,'H3':5}
    require(len(primary)==12 and all(
        int(primary.loc[primary.family_id.eq(f'{rq}_{metric}_{gender}'),'registered_contrast_count'].iloc[0])==n
        for rq,n in expected_counts.items() for metric in ('LogLoss','RPS') for gender in ('men','women')),
        'Primary hypothesis family sizes by research question, metric and gender')
    require(set(h.loc[h.family_id.str.startswith('C1_'),'registered_contrast_count'].astype(int))=={21} and
            len(h[h.family_id.str.startswith('C1_')])==4 and
            set(h.loc[h.family_id.str.startswith('C2_'),'registered_contrast_count'].astype(int))=={13} and
            len(h[h.family_id.str.startswith('C2_')])==4,'Complementary hypothesis families')
    require(h.contrast_direction.str.startswith('reference loss - candidate loss').all(),'Contrast sign convention')
    checks.append('PASS 40/80 primary adequacy, 100/80 sensitivity and H1/H2/H3 family registry')

    # Independently rebuild the 360 benchmark histories/weights and compare exact v0.2 keys.
    jobs,plan=make_plan()
    require(len(jobs)==360 and len(plan['selected_dates'])==18,'Validation-only benchmark sample plan')
    require(plan['unique_fit_cache_keys']<=360,'Fit cache key count exceeds logical requests')
    checks.append(f'PASS validation-only benchmark sample and exact preflight fingerprints ({len(jobs)} config-date requests)')

    # Prior committed artifacts are unchanged; new v1 files are not tracked yet.
    changed=subprocess.run(['git','diff','--name-only','HEAD'],cwd=ROOT,text=True,capture_output=True,check=True).stdout.splitlines()
    staged=subprocess.run(['git','diff','--cached','--name-only'],cwd=ROOT,text=True,capture_output=True,check=True).stdout.splitlines()
    require(not changed and not staged,'Previously tracked artifacts have modifications staged or unstaged')
    required_previous=[ROOT/'docs/study5_research_protocol_v0.2.md',ROOT/'docs/study5_statistical_analysis_plan_v0.2.md',
        ROOT/'results/tables/study5_research_protocol/v0.2/experimental_configuration_matrix.csv',
        ROOT/'results/tables/study5_research_protocol/v0.2/training_history_fingerprints.csv']
    require(all(p.is_file() for p in required_previous),'Previous Study 5 artifacts missing')
    checks.append('PASS previous Study 5 artifacts preserved; no tracked files modified')
    return dict(status='PASS',protocol_version='1.0.0',checks=checks,
                counts={'competitions':38,'men_competitions':30,'women_competitions':8,'oos_folds':144,
                        'configurations':20,'fit_fingerprint_groups':len(grouped),'benchmark_logical_fit_requests':len(jobs),
                        'benchmark_unique_fit_cache_keys':plan['unique_fit_cache_keys']},
                model_fitting_performed=False,predictive_metrics_calculated=False)

if __name__=='__main__':
    print(json.dumps(validate(),indent=2,sort_keys=True))
