import csv, re, collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/tables/study5_research_protocol'
OUT.mkdir(parents=True,exist_ok=True)

def read_csv(p):
    with (ROOT/p).open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))
def write_csv(name, rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def cyc(s):
    s=str(s).strip()
    if re.fullmatch(r'\d{4}-\d{4}',s): return s[:4]+'/'+s[-2:]
    return s.replace('-', '/')

def main():
    avail=read_csv('results/tables/study5_historical_availability/competition_availability.csv')
    complete={ (r['gender'],r['competition_code']):{cyc(x) for x in r['complete_cycle_ids'].split(';') if x} for r in avail }
    # Load only columns needed from prior fixture-window file.
    fw=read_csv('results/tables/study5_short_window_availability/fixture_window_availability.csv')
    groups=collections.defaultdict(list)
    for r in fw:
        key=(r['gender'],r['competition_code'],r['competition'],cyc(r['cycle']))
        groups[key].append(r)
    # Per competition season order uses earliest observed fixture date.
    bycomp=collections.defaultdict(list)
    for (g,c,n,s),rows in groups.items():
        if s in complete.get((g,c),set()):
            bycomp[(g,c,n)].append((min(x['prediction_date'] for x in rows),s,rows))
    fold_rows=[]
    for comp, cycles in sorted(bycomp.items()):
        g,c,n=comp
        cycles.sort(key=lambda x:x[0])
        for i,(first,season,rows) in enumerate(cycles):
            role='warmup' if i==0 else 'validation' if i==1 else 'out_of_sample'
            if role!='out_of_sample': continue
            for window in ('3_months','6_months','12_months','18_months','24_months','36_months','expanding'):
                x=[a for a in rows if a['window']==window]
                if not x: continue
                bydate=collections.defaultdict(list)
                for a in x: bydate[a['prediction_date']].append(a)
                dates=sorted(bydate)
                first_rows=bydate[dates[0]]
                positive=[a for a in x if int(a['training_matches'])>0]
                nfixture=len(x); npos=len(positive)
                zero_slots=sum((a['home_zero_history']=='True')+(a['away_zero_history']=='True') for a in x)
                total_slots=2*nfixture
                fold_rows.append(dict(gender=g,competition_code=c,competition=n,window=window,test_cycle=season,fold_index=i-1,
                    first_test_date=dates[0],last_test_date=dates[-1],candidate_test_fixtures=nfixture,
                    test_dates=len(dates),training_matches_on_first_test_date=max([int(a['training_matches']) for a in first_rows] or [0]),
                    fixtures_with_nonempty_history=npos,fixtures_without_nonempty_history=nfixture-npos,
                    eligible_fixture_pct_nonempty_history=round(100*npos/nfixture,3) if nfixture else 0,
                    cold_start_team_slots=zero_slots,total_team_fixture_slots=total_slots,
                    cold_start_team_slot_pct=round(100*zero_slots/total_slots,3) if total_slots else 0,
                    fit_dates_with_nonempty_history=sum(any(int(a['training_matches'])>0 for a in bydate[d]) for d in dates),
                    fold_status='complete candidate OOS cycle; empty-history dates retained as forecast failures',
                    source_cycle_status='complete in Task 28 availability ledger'))
    write_csv('competition_fold_eligibility.csv',fold_rows)

    # Configuration matrix; parameters are explicitly part of the config identity.
    windows=['3_months','6_months','12_months','18_months','24_months','36_months','expanding']
    configs=[]
    for w in windows:
        configs.append(dict(experiment='A_historical_depth',configuration_id=f'uniform_{w}',window=w,weight_family='uniform',parameter='none',parameter_value='1',reference_grid='none',role='primary depth comparison',shared_history_support='window-specific'))
    for xi in [0.0009,0.0018,0.0036,0.005,0.007]:
        configs.append(dict(experiment='B_temporal_weighting',configuration_id=f'expanding_exponential_xi_{xi:g}',window='expanding',weight_family='exponential',parameter='xi_per_day',parameter_value=xi,reference_grid='Study 3/4 refined decay grid; xi=0 is shared expanding uniform baseline',role='primary weighting candidate',shared_history_support='identical expanding history'))
    for eta in [0.25,0.5,0.75,1.0]:
        configs.append(dict(experiment='B_temporal_weighting',configuration_id=f'expanding_linear_eta_{eta:g}',window='expanding',weight_family='linear_age_taper',parameter='eta',parameter_value=eta,reference_grid='eta in {0.25,0.50,0.75,1.00}; eta=0 is shared uniform baseline',role='primary weighting candidate',shared_history_support='identical expanding history'))
    for gamma in [0.25,0.5,0.75,0.9]:
        configs.append(dict(experiment='B_temporal_weighting',configuration_id=f'expanding_season_gamma_{gamma:g}',window='expanding',weight_family='season_geometric',parameter='gamma_per_completed_cycle',parameter_value=gamma,reference_grid='gamma in {0.25,0.50,0.75,0.90}; gamma=1 is shared uniform baseline',role='primary weighting candidate',shared_history_support='identical expanding history'))
    write_csv('experimental_configuration_matrix.csv',configs)

    # Workload estimate: one fit per configuration and prediction date within a competition; all same-day fixtures share fit.
    config_by_window=collections.Counter(x['window'] for x in configs)
    work=[]
    for gender in ('men','women'):
        fs=[x for x in fold_rows if x['gender']==gender]
        agg=collections.defaultdict(lambda:collections.Counter())
        for x in fs:
            k=x['competition_code']; a=agg[k]
            a['folds']+=1; a['fixtures']+=int(x['candidate_test_fixtures']); a['dates']+=int(x['test_dates'])
            a['available_dates']+=int(x['fit_dates_with_nonempty_history'])
            a['positive_fixtures']+=int(x['fixtures_with_nonempty_history'])
        comps=list(agg.values())
        ncomp=len(agg)
        fits_a=0; fits_b=0; fits_all=0; predrows=0
        # Counts by competition/window/date from fold data; availability is date-level and robustly reconstructed by grouping rows.
        for c in sorted({x['competition_code'] for x in fs}):
            rowsc=[x for x in fs if x['competition_code']==c]
            fold_by_cycle={x['test_cycle']:x for x in rowsc}
            all_dates=set(); dates_by_window=collections.Counter(); fixture_by_window=collections.Counter()
            for fold in fold_by_cycle.values():
                for w in windows:
                    rows_season=groups[(gender,c,fold['competition'],cyc(fold['test_cycle']))]
                    wx=[a for a in rows_season if a['window']==w]
                    fixture_by_window[w]+=len(wx)
                    dct=collections.defaultdict(list)
                    for a in wx:dct[a['prediction_date']].append(a)
                    dates_by_window[w]+=sum(any(int(a['training_matches'])>0 for a in dct[d]) for d in dct)
            fits_a+=sum(dates_by_window[w] for w in windows)
            fits_b+=dates_by_window['expanding']*14
            fits_all+=sum(dates_by_window[w] for w in windows)+dates_by_window['expanding']*13
            predrows+=sum(fixture_by_window[w] for w in windows)+fixture_by_window['expanding']*13
        totalfixtures=sum(int(x['candidate_test_fixtures']) for x in fs)
        totaldates=sum(int(x['test_dates']) for x in fs)
        work.append(dict(gender=gender,competitions_with_3plus_complete_cycles=ncomp,
            candidate_oos_season_folds=len({(x['competition_code'],x['test_cycle']) for x in fs}),candidate_oos_fixtures=sum(max(int(x['candidate_test_fixtures']) for x in fs if (x['competition_code'],x['test_cycle'])==key) for key in {(x['competition_code'],x['test_cycle']) for x in fs}),candidate_oos_dates=sum(max(int(x['test_dates']) for x in fs if (x['competition_code'],x['test_cycle'])==key) for key in {(x['competition_code'],x['test_cycle']) for x in fs}),
            configuration_fits_experiment_A=fits_a,configuration_fits_experiment_B=fits_b,
            combined_unique_configuration_date_fits=fits_all,
            prediction_rows_to_write_all_configs=predrows,
            estimate_basis='one model fit per competition/configuration/prediction date with nonempty training; all matches on date share fit',
            caveat='excludes validation-selection refits, optimizer retries (none planned), and dates where empty history yields failure rows; convergence unmeasured'))
    write_csv('computational_workload_estimate.csv',work)

    # Approval questions as concrete protocol decisions.
    questions=[
     dict(id='D1',decision='Primary cohort inclusion gate',proposal='Retain all 38 existing competitions and all complete candidate cycles; keep incomplete/unverified cycle rows flagged and run an exclusion sensitivity.',impact='Maximizes requested coverage while making data quality visible.',approval_required='yes'),
     dict(id='D2',decision='Chronological split',proposal='Per competition: earliest complete cycle = warm-up; next = validation; every later complete cycle = out-of-sample rolling-origin fold.',impact='Four-cycle competitions provide two OOS folds; six-cycle competitions provide four. Validation and fold counts depend on cycle ledger.',approval_required='yes'),
     dict(id='D3',decision='Weighting comparison support',proposal='Compare weight families on the same expanding-history support; keep Experiment A as uniform-only across seven depths. This separates window length from weighting and limits compute.',impact='Does not estimate a full depth-by-weighting interaction; optional interaction can be added if approved.',approval_required='yes'),
     dict(id='D4',decision='Temporal-weight selection',proposal='Use validation-cycle Log Loss on the all-configuration successful intersection; freeze one weighting configuration per competition for fixed OOS; report validation ties by simpler/less concentrated weighting.',impact='Selection is validation-only; test results cannot select configurations.',approval_required='yes'),
     dict(id='D5',decision='Fixed and rolling reselection',proposal='Primary fixed configuration selected once from the first validation cycle; secondary rolling-origin analysis reselects using only the immediately preceding completed cycle before each OOS fold.',impact='Secondary fold estimates are dependent and represent an adaptive pipeline rather than a single untouched holdout.',approval_required='yes'),
     dict(id='D6',decision='Incomplete cycles as training history',proposal='Retain scored rows from incomplete/unverified cycles in the primary observed-history pool with provenance flags; exclude those cycles from warm-up/validation/OOS and repeat sensitivity excluding them from training.',impact='Uses available history while exposing uncertainty; effect may be greatest for windows crossing an incomplete season.',approval_required='yes'),
     dict(id='D7',decision='Gender/sample summaries',proposal='Report men and women separately, alongside pooled match-weighted and equal-competition summaries within each sample; do not interpret gender contrasts causally.',impact='Different source panels and competition structures prevent a matched causal interpretation.',approval_required='yes'),
     dict(id='D8',decision='Inference blocks and multiplicity',proposal='Use within-competition moving temporal blocks of 28 calendar days as primary, 7/14 days as sensitivity; Holm within predeclared metric/comparison families.',impact='Block length and family definitions affect uncertainty and adjusted p-values.',approval_required='yes'),
    ]
    write_csv('researcher_decisions_for_approval.csv',questions)
    # Window-level pre-fit availability across OOS folds, without excluding cold starts.
    summary=[]
    for gender in ('men','women'):
        for w in windows:
            q=[x for x in fold_rows if x['gender']==gender and x['window']==w]
            fixtures=sum(int(x['candidate_test_fixtures']) for x in q)
            positive=sum(int(x['fixtures_with_nonempty_history']) for x in q)
            cold=sum(int(x['cold_start_team_slots']) for x in q)
            slots=sum(int(x['total_team_fixture_slots']) for x in q)
            nofirst=sum(int(x['training_matches_on_first_test_date'])==0 for x in q)
            summary.append(dict(gender=gender,window=w,candidate_oos_folds=len(q),candidate_test_fixtures=fixtures,
                fixtures_with_nonempty_competition_history=positive,fixtures_with_empty_competition_history=fixtures-positive,
                percent_fixtures_with_nonempty_history=round(100*positive/fixtures,3) if fixtures else 0,
                cold_start_team_fixture_slots=cold,total_team_fixture_slots=slots,
                cold_start_team_slot_pct=round(100*cold/slots,3) if slots else 0,
                folds_with_empty_history_at_first_fixture=nofirst,
                interpretation='data availability before fit only; team cold starts and convergence are reported separately'))
    write_csv('window_fold_coverage_summary.csv',summary)
    # Complete and incomplete cycle role map reused to declare fold order before fitting.
    role_rows=[]
    for row in avail:
        g,c=row['gender'],row['competition_code']; comp=row['competition']
        good=[cyc(x) for x in row['complete_cycle_ids'].split(';') if x]
        bad=[cyc(x) for x in row['incomplete_or_unverified_cycle_ids'].split(';') if x]
        observed=[]
        for season in good+bad:
            q=groups.get((g,c,comp,season),[])
            q=[x for x in q if x['window']=='expanding']
            if q:
                first=min(x['prediction_date'] for x in q); last=max(x['prediction_date'] for x in q); n=len(q)
            else: first=last=''; n=0
            status='complete in Task 28 availability ledger' if season in good else 'incomplete/unverified in Task 28 availability ledger'
            observed.append((first,season,status,last,n))
        observed.sort(key=lambda x:x[0])
        complete_idx=0
        for first,season,status,last,n in observed:
            if status.startswith('complete'):
                role=('warmup' if complete_idx==0 else 'validation' if complete_idx==1 else 'out_of_sample')
                complete_idx+=1
            else: role='not a fold; flagged historical rows only'
            role_rows.append(dict(gender=g,competition_code=c,competition=comp,cycle=season,cycle_status=status,
                proposed_role=role,first_fixture_date=first,last_fixture_date=last,candidate_result_fixtures=n,
                complete_cycle_rank=complete_idx if status.startswith('complete') else '',
                note='Role assignment is a draft split for review; no fitting or test inspection.'))
    write_csv('competition_cycle_role_matrix.csv',role_rows)

if __name__ == '__main__':
    main()
